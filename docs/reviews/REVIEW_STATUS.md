# Independent review status

Last checked: 2026-12-12.

| Reviewer | Current access path | Status | Limitation |
|---|---|---|---|
| Grok | Existing GitHub issue #7; optional xAI API step in the review workflow | Scope request covers PRs #13–#15; no complete findings received | xAI API calls may incur charges. The workflow requires the explicit `enable_grok=true` input and is disabled by default. No paid call has been initiated. |
| Gemini | Existing GitHub issue #8; Gemini API step in the review workflow | One earlier automated response was incomplete; it is not a completed review. The workflow is now prepared to inspect exact PR #13, #14, and #15 source branches. | Requires a configured `GEMINI_API_KEY` Actions secret. No new review run has been dispatched from this session. |
| GitHub Copilot code review | Request `@copilot` as reviewer on PRs #13–#15, if the feature is available | Review brief and repository instructions are ready; no Copilot review has been requested or received. | Availability depends on GitHub account/organization eligibility. GitHub documents AI-credit consumption for code-review effort levels; no review was triggered without a confirmed no-cost allowance. |
| ChatGPT | `docs/reviews/CHATGPT_STATIC_AUDIT.md` | Static audit and arithmetic checks documented | This is not an independent external review, human approval, or execution of the full live experiment. |

## Review workflow correction

The review workflow previously checked out only `main`, while the review assignment referred to draft PRs. That would not have provided the current PR source code to the external reviewers.

The PR #13 branch now changes the workflow to:
- Check out main plus the exact source branches for PRs #13, #14, and #15.
- Record and include each checkout's commit SHA in the review context.
- Ask both providers to inspect the relevant code, docs, schemas, tests, protocol calculations, and branch differences.
- Validate that a response completed normally and contains all required report sections before posting it.
- Keep Grok disabled by default because xAI API usage may incur charges; it requires an explicit workflow input.
- Preserve raw provider responses and validation diagnostics as workflow artifacts.

The workflow has **not** been dispatched from this session. Its presence on a draft PR branch does not itself execute it. The current GitHub connector available here supports reading GitHub resources but does not expose a workflow-dispatch action.

## Copilot review instructions

If Copilot code review is available without additional charge:
1. Open PR #13, #14, or #15 on GitHub.
2. In the Reviewers section, choose Copilot and request a review.
3. Ask it to use `docs/reviews/INDEPENDENT_REVIEW_BRIEF.md` and inspect the exact PR diff and source revision.
4. Preserve its comments and review overview; do not treat a default comment review as approval.

If GitHub shows an AI-credit cost or upgrade prompt, stop rather than incur a charge without explicit budget approval.

## Review boundary

These assignments are requests, not evidence that a model has begun or completed a review. No external API call, live experiment, participant data collection, publication, or merge has been initiated by this review-preparation update. Model-generated reviews are technical input, not human approval.
