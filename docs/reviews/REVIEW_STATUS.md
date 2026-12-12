# Independent review status

Last checked: 2026-12-12.

| Reviewer | Current access path | Status | Limitation |
|---|---|---|---|
| Grok | Existing GitHub issue #7 | Scope update posted; no review findings received | Paid API workflow not triggered under no-capital rule. |
| Gemini | Existing GitHub issue #8 | One incomplete automated response received; scope update posted; no complete review | The partial calculation omits cases and has no verdict. Do not count it as a completed review. No repeat API call without separate approval. |
| Copilot Free | `docs/reviews/INDEPENDENT_REVIEW_BRIEF.md` for interactive Copilot Chat | Assignment prepared; no autonomous review session launched | Copilot Free cannot be launched as an unattended cloud agent from ChatGPT. |

The Grok and Gemini issues were updated with a request to include PRs #13 and #14. PR #15 was opened afterward to harden the NX-BLIND-01 prediction lock; reviewers should include it as well. These scope comments are requests, not evidence that either agent has begun or completed a review.

## Review boundary

The review brief covers draft PR #13, draft PR #14, and the existing protocol materials. A reviewer must inspect exact source revisions, independently reproduce calculations, and distinguish offline synthetic plumbing from live AI communication evidence.

No reviewer has permission to merge, publish, spend money, call paid APIs, start a live experiment, or collect participant data.
