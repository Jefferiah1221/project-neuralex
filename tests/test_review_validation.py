"""Offline tests for independent-review response extraction and validation."""
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import three_agent_review as review  # noqa: E402


VALID_REVIEW = """- Verdict: REVISE
- Critical / major / minor issues: One major issue remains; no critical issue identified.
- Calculations and derivations: The calculation was independently checked from the supplied definitions. The assumptions and intermediate steps are stated here in enough detail to audit the result.
- Tests actually performed: No code was executed; this is a document-only review. The reviewer checked the described equations and listed the limits of that check.
- Edits recommended: Clarify the split-selection description and add a reproducible fixture for the calculation.
- Remaining uncertainty: The implementation and live receiver behavior have not been independently exercised. This report is provisional and should not be treated as a result from an experiment.
The review is complete, and the remaining work is to resolve the stated limitations before any experiment proceeds.
"""


class TestReviewValidation(unittest.TestCase):
    def test_accepts_complete_structured_review(self):
        self.assertEqual(review.validate_review_text(VALID_REVIEW), VALID_REVIEW.strip())

    def test_rejects_empty_review(self):
        with self.assertRaisesRegex(ValueError, "empty"):
            review.validate_review_text("  ")

    def test_rejects_short_review(self):
        with self.assertRaisesRegex(ValueError, "too short"):
            review.validate_review_text("Verdict: REVISE")

    def test_rejects_missing_required_sections(self):
        incomplete = VALID_REVIEW.replace("- Remaining uncertainty:", "- Notes:")
        with self.assertRaisesRegex(ValueError, "remaining uncertainty"):
            review.validate_review_text(incomplete)

    def test_rejects_truncated_mid_report(self):
        truncated = VALID_REVIEW.split("- Tests actually performed:")[0]
        with self.assertRaises(ValueError):
            review.validate_review_text(truncated)


class TestGeminiExtraction(unittest.TestCase):
    def test_extracts_stopped_candidate_and_metadata(self):
        payload = {
            "candidates": [{
                "finishReason": "STOP",
                "content": {"parts": [{"text": VALID_REVIEW}]},
            }],
            "usageMetadata": {"totalTokenCount": 123},
        }
        text, metadata = review.extract_gemini_review(payload)
        self.assertEqual(text, VALID_REVIEW)
        self.assertEqual(metadata["finish_reason"], "STOP")
        self.assertEqual(metadata["usage_metadata"]["totalTokenCount"], 123)

    def test_rejects_max_tokens_candidate(self):
        payload = {
            "candidates": [{
                "finishReason": "MAX_TOKENS",
                "content": {"parts": [{"text": VALID_REVIEW}]},
            }]
        }
        text, metadata = review.extract_gemini_review(payload)
        self.assertEqual(text, VALID_REVIEW)
        with self.assertRaisesRegex(ValueError, "did not finish normally"):
            review.validate_completion("Gemini", metadata)

    def test_rejects_missing_candidate(self):
        text, metadata = review.extract_gemini_review({"candidates": []})
        self.assertEqual(text, "")
        self.assertEqual(metadata["candidate_count"], 0)
        with self.assertRaisesRegex(ValueError, "0 candidates"):
            review.validate_completion("Gemini", metadata)


class TestGrokExtraction(unittest.TestCase):
    def test_extracts_stopped_choice(self):
        payload = {
            "choices": [{
                "finish_reason": "stop",
                "message": {"content": VALID_REVIEW},
            }]
        }
        text, metadata = review.extract_grok_review(payload)
        self.assertEqual(text, VALID_REVIEW)
        self.assertEqual(metadata["finish_reason"], "stop")

    def test_rejects_length_finish_reason(self):
        payload = {
            "choices": [{
                "finish_reason": "length",
                "message": {"content": VALID_REVIEW},
            }]
        }
        text, metadata = review.extract_grok_review(payload)
        self.assertEqual(text, VALID_REVIEW)
        with self.assertRaisesRegex(ValueError, "did not finish normally"):
            review.validate_completion("Grok", metadata)


class TestMainPublicationGate(unittest.TestCase):
    def test_incomplete_gemini_response_is_saved_but_not_posted(self):
        raw = {
            "candidates": [{
                "finishReason": "MAX_TOKENS",
                "content": {"parts": [{"text": VALID_REVIEW}]},
            }],
            "usageMetadata": {"totalTokenCount": 4500},
        }
        with tempfile.TemporaryDirectory() as directory:
            with mock.patch.object(review, "ARTIFACT_DIR", pathlib.Path(directory)), \
                 mock.patch.object(review, "protocol_context", return_value="synthetic context"), \
                 mock.patch.object(review, "call_gemini", return_value=(raw, "mock-model")), \
                 mock.patch.object(review, "post_issue_comment") as post:
                with self.assertRaisesRegex(RuntimeError, "response withheld"):
                    review.main()
                post.assert_not_called()
            saved = json.loads((pathlib.Path(directory) / "gemini-response.json").read_text())
            self.assertEqual(saved["diagnostics"]["finish_reason"], "MAX_TOKENS")
            self.assertEqual(saved["raw_response"], raw)

    def test_complete_gemini_response_is_posted_after_validation(self):
        raw = {
            "candidates": [{
                "finishReason": "STOP",
                "content": {"parts": [{"text": VALID_REVIEW}]},
            }]
        }
        with tempfile.TemporaryDirectory() as directory:
            with mock.patch.object(review, "ARTIFACT_DIR", pathlib.Path(directory)), \
                 mock.patch.object(review, "protocol_context", return_value="synthetic context"), \
                 mock.patch.object(review, "call_gemini", return_value=(raw, "mock-model")), \
                 mock.patch.object(review, "post_issue_comment") as post:
                review.main()
                post.assert_called_once()
                self.assertIn("Automated independent review", post.call_args.args[1])

    def test_grok_is_not_added_without_key(self):
        with mock.patch.dict("os.environ", {"XAI_API_KEY": ""}, clear=False), \
             mock.patch.object(review, "protocol_context", return_value="synthetic context"), \
             mock.patch.object(review, "call_gemini", return_value=({
                 "candidates": [{
                     "finishReason": "STOP",
                     "content": {"parts": [{"text": VALID_REVIEW}]},
                 }]
             }, "mock-model")), \
             mock.patch.object(review, "post_issue_comment") as post, \
             tempfile.TemporaryDirectory() as directory, \
             mock.patch.object(review, "ARTIFACT_DIR", pathlib.Path(directory)):
            review.main()
            self.assertEqual(post.call_count, 1)


class TestAuditArtifact(unittest.TestCase):
    def test_saves_raw_response_and_validation_diagnostics(self):
        with tempfile.TemporaryDirectory() as directory:
            with mock.patch.object(review, "ARTIFACT_DIR", pathlib.Path(directory)):
                raw = {"candidates": [{"finishReason": "MAX_TOKENS"}]}
                review.save_review_artifact(
                    "Gemini", raw, {"finish_reason": "MAX_TOKENS"},
                    validation_error="truncated",
                )
                saved = json.loads((pathlib.Path(directory) / "gemini-response.json").read_text())
                self.assertEqual(saved["raw_response"], raw)
                self.assertEqual(saved["validation_error"], "truncated")


if __name__ == "__main__":
    unittest.main()
