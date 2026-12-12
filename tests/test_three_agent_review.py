"""Offline tests for multi-branch independent-review preparation."""
from __future__ import annotations

import os
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import three_agent_review as review


class TestThreeAgentReviewPreparation(unittest.TestCase):
    def test_review_context_includes_exact_revisions_for_all_source_groups(self):
        with tempfile.TemporaryDirectory() as directory:
            roots = {}
            for name, env_name in (
                ("main", "NEURALEX_MAIN_SHA"),
                ("pr13", "NEURALEX_PR13_SHA"),
                ("pr14", "NEURALEX_PR14_SHA"),
                ("pr15", "NEURALEX_PR15_SHA"),
            ):
                root = pathlib.Path(directory) / name
                root.mkdir()
                (root / "review-fixture.md").write_text(f"{name} source material", encoding="utf-8")
                roots[name] = root

            originals = (review.ROOT, review.PR13_ROOT, review.PR14_ROOT, review.PR15_ROOT)
            original_files = (review.MAIN_FILES, review.PR13_FILES, review.PR14_FILES, review.PR15_FILES)
            try:
                review.ROOT, review.PR13_ROOT, review.PR14_ROOT, review.PR15_ROOT = (
                    roots["main"], roots["pr13"], roots["pr14"], roots["pr15"]
                )
                review.MAIN_FILES = ["review-fixture.md"]
                review.PR13_FILES = ["review-fixture.md"]
                review.PR14_FILES = ["review-fixture.md"]
                review.PR15_FILES = ["review-fixture.md"]
                with patch.dict(os.environ, {
                    "NEURALEX_MAIN_SHA": "main-sha",
                    "NEURALEX_PR13_SHA": "pr13-sha",
                    "NEURALEX_PR14_SHA": "pr14-sha",
                    "NEURALEX_PR15_SHA": "pr15-sha",
                }, clear=False):
                    context = review.protocol_context()
            finally:
                review.ROOT, review.PR13_ROOT, review.PR14_ROOT, review.PR15_ROOT = originals
                review.MAIN_FILES, review.PR13_FILES, review.PR14_FILES, review.PR15_FILES = original_files

        for expected in (
            "main-sha", "pr13-sha", "pr14-sha", "pr15-sha",
            "main source material", "pr13 source material",
            "pr14 source material", "pr15 source material",
        ):
            self.assertIn(expected, context)

    def test_review_context_fails_instead_of_silently_truncating(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            (root / "review-fixture.md").write_text("complete source payload", encoding="utf-8")
            originals = (review.ROOT, review.PR13_ROOT, review.PR14_ROOT, review.PR15_ROOT)
            original_files = (review.MAIN_FILES, review.PR13_FILES, review.PR14_FILES, review.PR15_FILES)
            try:
                review.ROOT = root
                review.PR13_ROOT = root
                review.PR14_ROOT = root
                review.PR15_ROOT = root
                review.MAIN_FILES = ["review-fixture.md"]
                review.PR13_FILES = []
                review.PR14_FILES = []
                review.PR15_FILES = []
                with patch.object(review, "MAX_REVIEW_CONTEXT_CHARS", 10):
                    with self.assertRaisesRegex(RuntimeError, "rather than silently omitting"):
                        review.protocol_context()
            finally:
                review.ROOT, review.PR13_ROOT, review.PR14_ROOT, review.PR15_ROOT = originals
                review.MAIN_FILES, review.PR13_FILES, review.PR14_FILES, review.PR15_FILES = original_files

    def test_agent_prompts_cover_all_three_draft_prs(self):
        context = "fixture source context"
        for agent in ("Grok", "Gemini"):
            prompt = review.build_prompt(agent, context)
            self.assertIn("PR #13", prompt)
            self.assertIn("PR #14", prompt)
            self.assertIn("PR #15", prompt)
            self.assertIn("source revisions", prompt)
            self.assertIn("fixture source context", prompt)

    def test_gemini_review_requires_complete_normal_termination(self):
        raw = {
            "candidates": [{
                "finishReason": "STOP",
                "content": {"parts": [{"text": "Complete review body"}]},
            }],
            "usageMetadata": {"promptTokenCount": 100},
        }
        text, diagnostics = review.extract_gemini_review(raw)
        self.assertEqual(text, "Complete review body")
        review.validate_completion("Gemini", diagnostics)

        diagnostics["finish_reason"] = "MAX_TOKENS"
        with self.assertRaisesRegex(ValueError, "did not finish normally"):
            review.validate_completion("Gemini", diagnostics)

    def test_incomplete_review_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "too short"):
            review.validate_review_text("Verdict: REVISE")

    def test_grok_is_not_enabled_by_default(self):
        source = (ROOT / "scripts" / "three_agent_review.py").read_text(encoding="utf-8")
        self.assertIn('os.environ.get("NEURALEX_ENABLE_GROK_REVIEW", "").lower() == "true"', source)

    def test_github_actions_workflow_cannot_call_paid_grok_api(self):
        workflow = (ROOT / ".github" / "workflows" / "three-agent-review.yml").read_text(encoding="utf-8")
        self.assertNotIn("XAI_API_KEY", workflow)
        self.assertNotIn("enable_grok", workflow)
        self.assertIn("gemini-3.8-flash", (ROOT / "scripts" / "three_agent_review.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
