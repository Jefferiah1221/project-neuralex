#!/usr/bin/env python3
"""Run independent Gemini reviews and optional Grok reviews of public NEURALEX materials."""
import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(os.environ.get("NEURALEX_MAIN_DIR", os.environ.get("NEURALEX_SOURCE_DIR", "review-main")))
PR13_ROOT = pathlib.Path(os.environ.get("NEURALEX_PR13_DIR", "review-pr13"))
PR14_ROOT = pathlib.Path(os.environ.get("NEURALEX_PR14_DIR", "review-pr14"))
PR15_ROOT = pathlib.Path(os.environ.get("NEURALEX_PR15_DIR", "review-pr15"))
ARTIFACT_DIR = pathlib.Path(os.environ.get("NEURALEX_ARTIFACT_DIR", "review-artifacts"))
REPO = os.environ.get("GITHUB_REPOSITORY", "")
MAIN_FILES = [
    "docs/EXPERIMENT_NX_BLIND_01.md",
    "tools/nx_blind_01.py",
    "tools/generate_nx_blind_mapping.py",
    "tools/lock_predictions.py",
    "tests/test_lock_predictions.py",
    "tests/test_nx_blind_01.py",
    "tests/test_nx_blind_mapping.py",
    "tools/commitment.py",
    "tests/test_commitment.py",
    "docs/PREREGISTRATION_DRAFT.md",
    "docs/REVIEW_PACKET.md",
    "docs/NX003_AUDIT.md",
    "docs/NX_BLIND_01_OPERATOR_GUIDE.md",
    "docs/DATA_SCHEMA.md/DATA_SCHEMA.md",
    "docs/NX_BLIND_01_TIMESTAMPING.md",
]
PR13_FILES = [
    "AGENTS.md", "docs/AI_FIRST_ROSETTA_ARCHITECTURE.md",
    "docs/AGENT_ISOLATION_THREAT_MODEL.md", "docs/NX_AI_01_OFFLINE_LAB.md",
    "docs/NX_AI_01_PREREGISTRATION_DRAFT.md", "docs/AGENT_TASK_QUEUE.md",
    "schemas/receiver-packet.schema.json", "schemas/rosetta-entry.schema.json",
    "examples/rosetta-entry.synthetic.json", "tools/nx_ai_lab.py",
    "tools/nx_ai_isolation.py", "tools/nx_ai_receiver_worker.py",
    "tools/Dockerfile.nx-ai-receiver",
    "tests/test_nx_ai_lab.py", "tests/test_schema_contracts.py",
    "scripts/three_agent_review.py", "tests/test_three_agent_review.py",
    "tests/test_review_validation.py", ".github/workflows/three-agent-review.yml",
]
PR14_FILES = [
    "scripts/nx_blind_01_dry_run.py", "tests/test_nx_blind_01_dry_run.py",
    "docs/NX_BLIND_01_SYNTHETIC_DRY_RUN.md",
]
PR15_FILES = [
    "tools/lock_predictions.py", "tools/generate_nx_blind_mapping.py",
    "tools/export_expected_signals.py", "tests/test_lock_predictions.py",
    "tests/test_nx_blind_mapping.py", "tests/test_export_expected_signals.py",
    "docs/NX_BLIND_01_OPERATOR_GUIDE.md",
]

REQUIRED_SECTIONS = {
    "verdict": r"^\s*(?:[-*]\s*)?(?:#{1,6}\s*)?verdict\s*:",
    "critical/major/minor issues": r"^\s*(?:[-*]\s*)?(?:#{1,6}\s*)?(?:critical\s*/\s*major\s*/\s*minor issues|critical issues)",
    "calculations and derivations": r"^\s*(?:[-*]\s*)?(?:#{1,6}\s*)?calculations?(?: and derivations)?\s*:",
    "tests actually performed": r"^\s*(?:[-*]\s*)?(?:#{1,6}\s*)?tests?(?: actually)? performed\s*:",
    "exact edits recommended": r"^\s*(?:[-*]\s*)?(?:#{1,6}\s*)?(?:exact )?edits? recommended\s*:",
    "remaining uncertainty": r"^\s*(?:[-*]\s*)?(?:#{1,6}\s*)?remaining uncertainty\s*:",
}
MIN_REVIEW_CHARACTERS = 700
MAX_REVIEW_CONTEXT_CHARS = 300000


def protocol_context():
    parts = []
    loaded_files = 0

    def add_group(label, root, files, revision_env):
        nonlocal loaded_files
        revision = os.environ.get(revision_env, "unknown")
        parts.append(f"\n\n===== SOURCE GROUP: {label}; COMMIT: {revision} =====")
        for rel in files:
            path = root / rel
            if path.is_file():
                content = path.read_text(encoding="utf-8")
                parts.append(f"\n\n===== {label}/{rel} =====\n{content}")
                loaded_files += 1

    add_group("main-protocol", ROOT, MAIN_FILES, "NEURALEX_MAIN_SHA")
    add_group("PR-13-AI-first", PR13_ROOT, PR13_FILES, "NEURALEX_PR13_SHA")
    add_group("PR-14-synthetic-rehearsal", PR14_ROOT, PR14_FILES, "NEURALEX_PR14_SHA")
    add_group("PR-15-lock-hardening", PR15_ROOT, PR15_FILES, "NEURALEX_PR15_SHA")
    if loaded_files == 0:
        raise RuntimeError("No review source files found in the selected checkouts")
    context = "\n".join(parts)
    if len(context) > MAX_REVIEW_CONTEXT_CHARS:
        raise RuntimeError(
            f"review context is {len(context)} characters, above the "
            f"{MAX_REVIEW_CONTEXT_CHARS}-character limit; split the review rather "
            "than silently omitting source files"
        )
    return context


def http_json(url, headers, payload=None, timeout=120, retries=0):
    """Make one JSON request, optionally retrying explicitly transient HTTP failures.

    Retries are opt-in so non-idempotent GitHub comment creation is never repeated
    automatically. Gemini generation requests opt in with a small bounded retry.
    """
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="GET" if payload is None else "POST")
    retryable_statuses = {408, 429, 500, 502, 503, 504}
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:3000]
            safe_url = url.split("?", 1)[0]
            if exc.code not in retryable_statuses or attempt >= retries:
                raise RuntimeError(f"HTTP {exc.code} from {safe_url}: {detail}") from exc

            retry_after = exc.headers.get("Retry-After", "")
            try:
                delay = min(30, max(1, int(retry_after)))
            except (TypeError, ValueError):
                delay = min(30, 2 ** (attempt + 1))
            print(
                f"Transient HTTP {exc.code}; retrying request "
                f"({attempt + 1}/{retries}) after {delay}s.",
                file=sys.stderr,
                flush=True,
            )
            time.sleep(delay)


def build_prompt(agent, context):
    role = (
        "You are Grok acting as an independent adversarial challenger. Find the strongest alternative explanations, leakage, design flaws, and unsupported claims."
        if agent == "Grok" else
        "You are Gemini acting as an independent technical and statistical verifier. Reproduce calculations, inspect implementation logic, and identify testable gaps."
    )
    return f"""{role}

Project NEURALEX task: independently review the exact source revisions included below. Review PR #13 (AI-first architecture and NX-AI-01 dual-decoder harness), PR #14 (NX-BLIND-01 synthetic dry-run), PR #15 (prediction-lock hardening), and the main-branch NX-BLIND-01 protocol. Review before reading any other agent's review.
Use only the public repository material included below. Do not claim to have run code or tests unless you actually did; state what you could and could not verify. Source group headers include the commit SHA for each reviewed branch.

Review:
1. PR #13: receiver Docker isolation, read-only root and bind mounts, UID/GID, no-network configuration, resource limits, workspace permissions, packet/prediction validation, prediction locks, dual-decoder assumptions, schema contracts, and scientific claims.
2. PR #14: schedule/split generation, synthetic mapping, commitment, prediction lock, scoring, and the fact that its synthetic oracle knows the mapping.
3. PR #15: exact trial-ID coverage, expected-signal matching, CSV header allowlist, private artifact directory checks, mapping generator, and failure/cleanup paths.
4. Main protocol: the claimed 72 qualifying splits, graph degree/connectivity, split selection, token identifiability, four-repeat plurality chance calculation with ties counted incorrect, trial counts, AB/BA balance, commitment canonicalization, lock/reveal, and leakage.
5. Identify inconsistencies across main and draft branches, strongest alternative explanations, and any claim that overstates what the evidence demonstrates.
6. Give exact corrections with file/function/section references and severity.

Return a complete report using these exact section labels, in this order:
- Verdict:
- Critical / major / minor issues:
- Calculations and derivations:
- Tests actually performed:
- Edits recommended:
- Remaining uncertainty:

Be explicit when no code or tests were run. If a section has no findings, write "None identified" rather than omitting it. Finish with a clear final sentence. Do not stop mid-calculation.

This is review only. No experiment, public claim, spending, or merge is authorized. Never request secrets, credentials, private prompts, or hidden reasoning.

PUBLIC PROJECT MATERIAL:
{context}
"""


def validate_review_text(review):
    """Reject empty, short, or structurally incomplete reviews before publication."""
    if not isinstance(review, str) or not review.strip():
        raise ValueError("review text is empty")
    normalized = review.strip()
    if len(normalized) < MIN_REVIEW_CHARACTERS:
        raise ValueError(
            f"review is too short ({len(normalized)} characters; "
            f"minimum {MIN_REVIEW_CHARACTERS})"
        )
    missing = [
        label for label, pattern in REQUIRED_SECTIONS.items()
        if not re.search(pattern, normalized, flags=re.IGNORECASE | re.MULTILINE)
    ]
    if missing:
        raise ValueError("review is missing required sections: " + ", ".join(missing))
    return normalized


def extract_gemini_review(payload):
    """Extract text and diagnostics without discarding incomplete-response metadata."""
    if not isinstance(payload, dict):
        raise ValueError("Gemini response is not a JSON object")
    candidates = payload.get("candidates") or []
    diagnostics = {
        "provider": "Gemini",
        "candidate_count": len(candidates),
        "prompt_feedback": payload.get("promptFeedback"),
        "usage_metadata": payload.get("usageMetadata"),
    }
    if not candidates:
        diagnostics["finish_reason"] = None
        diagnostics["text_characters"] = 0
        return "", diagnostics
    candidate = candidates[0]
    diagnostics["finish_reason"] = candidate.get("finishReason")
    response_content = candidate.get("content") or {}
    parts = response_content.get("parts") or []
    text_parts = [part.get("text", "") for part in parts if isinstance(part, dict)]
    review = "".join(text_parts)
    diagnostics["text_characters"] = len(review)
    return review, diagnostics


def extract_grok_review(payload):
    """Extract text and diagnostics without discarding incomplete-response metadata."""
    if not isinstance(payload, dict):
        raise ValueError("Grok response is not a JSON object")
    choices = payload.get("choices") or []
    diagnostics = {"provider": "Grok", "choice_count": len(choices)}
    if not choices:
        diagnostics.update({"finish_reason": None, "text_characters": 0})
        return "", diagnostics
    choice = choices[0]
    diagnostics["finish_reason"] = choice.get("finish_reason")
    message = choice.get("message") or {}
    review = message.get("content", "")
    diagnostics["text_characters"] = len(review) if isinstance(review, str) else 0
    return review, diagnostics


def validate_completion(agent, diagnostics):
    """Require one normally terminated candidate/choice before content validation."""
    if agent == "Gemini":
        if diagnostics.get("candidate_count") != 1:
            raise ValueError(
                f"Gemini response contains {diagnostics.get('candidate_count', 0)} candidates"
            )
        if diagnostics.get("finish_reason") != "STOP":
            raise ValueError(
                "Gemini candidate did not finish normally "
                f"(finishReason={diagnostics.get('finish_reason')!r})"
            )
    elif agent == "Grok":
        if diagnostics.get("choice_count") != 1:
            raise ValueError(
                f"Grok response contains {diagnostics.get('choice_count', 0)} choices"
            )
        if diagnostics.get("finish_reason") != "stop":
            raise ValueError(
                "Grok choice did not finish normally "
                f"(finish_reason={diagnostics.get('finish_reason')!r})"
            )


def save_review_artifact(agent, raw_response, diagnostics, review=None, validation_error=None):
    """Persist provider response and validation metadata for private workflow auditing."""
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    path = ARTIFACT_DIR / f"{agent.lower()}-response.json"
    record = {
        "agent": agent,
        "run_id": os.environ.get("GITHUB_RUN_ID", "local"),
        "diagnostics": diagnostics,
        "raw_response": raw_response,
        "extracted_review": review,
        "validation_error": validation_error,
    }
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {agent} response and validation metadata to {path}")


def call_gemini(prompt):
    key = os.environ["GEMINI_API_KEY"]
    model = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    result = http_json(
        url, {"Content-Type": "application/json", "x-goog-api-key": key},
        {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
         "generationConfig": {"temperature": 0.2, "maxOutputTokens": 4500}},
        retries=3,
    )
    return result, model


def call_grok(prompt):
    key = os.environ["XAI_API_KEY"]
    model = os.environ.get("XAI_MODEL", "grok-4.7")
    result = http_json(
        "https://api.x.ai/v1/chat/completions",
        {"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        {"model": model, "messages": [{"role": "user", "content": prompt}],
         "temperature": 0.2, "max_completion_tokens": 4500, "n": 1},
    )
    return result, model


def post_issue_comment(issue_number, body):
    if not REPO:
        raise RuntimeError("GITHUB_REPOSITORY is not configured")
    url = f"https://api.github.com/repos/{REPO}/issues/{issue_number}/comments"
    http_json(url, {
        "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "Content-Type": "application/json",
    }, {"body": body}, timeout=60)


def main():
    context = protocol_context()
    reviewers = [("Gemini", 8, call_gemini, extract_gemini_review)]
    grok_requested = os.environ.get("NEURALEX_ENABLE_GROK_REVIEW", "").lower() == "true"
    if grok_requested and os.environ.get("XAI_API_KEY"):
        reviewers.append(("Grok", 7, call_grok, extract_grok_review))
    elif grok_requested:
        print("Grok review requested but XAI_API_KEY is not configured; skipping.", file=sys.stderr)
    else:
        print("Grok review not enabled for this run; no xAI API request will be made.")

    for agent, issue, caller, extractor in reviewers:
        print(f"Requesting independent {agent} review...")
        raw_response, model = caller(build_prompt(agent, context))
        diagnostics = {"provider": agent, "model": model}
        review = None
        try:
            review, extracted_diagnostics = extractor(raw_response)
            diagnostics.update(extracted_diagnostics)
            validate_completion(agent, diagnostics)
            review = validate_review_text(review)
        except Exception as exc:
            diagnostics["validation_status"] = "rejected"
            save_review_artifact(agent, raw_response, diagnostics, review, str(exc))
            raise RuntimeError(
                f"{agent} response withheld; validation failed: {exc}. "
                f"See the {agent.lower()} workflow artifact."
            ) from exc

        diagnostics["validation_status"] = "accepted"
        save_review_artifact(agent, raw_response, diagnostics, review)
        comment = (
            f"## Automated independent review — {agent}\n\n"
            f"- Model: `{model}`\n"
            f"- Source: public NEURALEX protocol files checked out by this workflow\n"
            f"- Run: `{os.environ.get('GITHUB_RUN_ID', 'local')}`\n\n"
            f"> This is an API-generated review, not a human review. It is not proof of correctness. "
            f"Claims about tests are limited to what the model explicitly reports.\n\n"
            f"{review}"
        )
        post_issue_comment(issue, comment)
        print(f"Posted validated {agent} review to issue #{issue}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
