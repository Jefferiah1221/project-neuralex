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

## Gemini and Grok workflow

The updated workflow is `.github/workflows/three-agent-review.yml`. To launch it from GitHub Actions, select the `docs/copilot-agent-guidance` ref, set `enable_gemini=true`, and use the default exact branch refs for PRs #13–#15. It requires a repository Actions secret named `GEMINI_API_KEY`. This connector can inspect workflow runs but cannot dispatch one, so a manual GitHub Actions launch is currently required.

Leave `enable_grok=false` unless the xAI secret is configured and the owner explicitly accepts any API charges. If enabled, the workflow sends the same exact-source review context to Grok. The default is off.

## Copilot Free Chat fallback

The user's Copilot Free plan does not include GitHub's premium Copilot code-review feature. A repository-scoped Copilot Chat review can still be attempted interactively, using `docs/reviews/COPILOT_FREE_CHAT_REVIEW_PROMPT.md`. The prompt asks Copilot to inspect exact revisions for PRs #13–#15 and the main protocol, and to state any source it cannot access. This requires the user to submit it in Copilot Chat; no autonomous session is available from this connection.

## Review boundary

These assignments are requests, not evidence that a model has begun or completed a review. No external API call, live experiment, participant data collection, publication, or merge has been initiated by this review-preparation update. Model-generated reviews are technical input, not human approval.
