# Independent review status

Last checked: 2026-12-12.

| Reviewer | Current access path | Status | Limitation |
|---|---|---|---|
| Grok | Existing GitHub issue #7; manual Grok Free Chat prompt at `docs/reviews/GROK_FREE_CHAT_REVIEW_PROMPT.md` | Scope request covers PRs #13–#15; no complete findings received | xAI confirms API usage is billed per token. The API is disabled. Free web chat is a manual fallback subject to free-account limits; no API request or paid plan is authorized. |
| Gemini | Existing GitHub issue #8; optional Gemini API step in the review workflow | One earlier automated response was incomplete; it is not a completed review. The workflow is prepared to inspect exact PR #13, #14, and #15 source branches. | `gemini-3.8-flash` has a listed free input/output tier, but quotas and model availability vary. The workflow must use only that free tier, no paid tier or billable tools, and stop on quota errors. Requires a configured `GEMINI_API_KEY` Actions secret. No new review run has been dispatched. |
| GitHub Copilot code review | Premium PR review feature | Not included in Copilot Free. No review requested. | Do not trigger paid review. Use the manual Copilot Free Chat prompt instead. |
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

The workflow has **not** been dispatched from this session. Its presence on a draft PR branch does not itself execute it. The current GitHub connection can inspect GitHub resources but does not expose a workflow-dispatch action.

## Gemini and Grok workflow

The updated workflow is `.github/workflows/three-agent-review.yml`. Gemini 3.8 Flash currently lists free input and output tokens on the Gemini Developer API free tier, subject to quotas. The workflow does not configure Google Search grounding or other paid tools. Use only a Free-tier project/key; if free quota is exhausted or the project is upgraded, stop rather than incur charges. The prompt includes public repository source only, and Google's Free tier may use submitted content to improve its products.

**Grok stays disabled in the API workflow.** xAI confirms API usage is billed per token; a free Console account or Playground does not make API calls free. The no-cost route is manual use of Grok's free chat UI with `docs/reviews/GROK_FREE_CHAT_REVIEW_PROMPT.md`. If free chat asks for payment or upgrade, stop.

The workflow has not been dispatched from this session; launch it manually from GitHub Actions with `enable_gemini=true` and `enable_grok=false` if a free Gemini quota is available.

## Copilot Free Chat fallback

The user's Copilot Free plan does not include GitHub's premium Copilot code-review feature. A repository-scoped Copilot Chat review can still be attempted interactively, using `docs/reviews/COPILOT_FREE_CHAT_REVIEW_PROMPT.md`. The prompt asks Copilot to inspect exact revisions for PRs #13–#15 and the main protocol, and to state any source it cannot access. This requires the user to submit it in Copilot Chat; no autonomous session is available from this connection.

## Review boundary

These assignments are requests, not evidence that a model has begun or completed a review. No external API call, live experiment, participant data collection, publication, or merge has been initiated by this review-preparation update. Model-generated reviews are technical input, not human approval.


## No-cost funding and revenue preparation

A planning-only capital strategy has been added at `docs/FUNDING_AND_REVENUE_PLAN.md`. It prioritizes the existing $150 pilot offer, scoped benchmark and reproducibility services, GitHub Sponsors after payout setup, free Louisiana Technology Transfer Office counseling/Phase 0 fit assessment, and selected open-source research support. No application, customer outreach, or solicitation has been sent.
