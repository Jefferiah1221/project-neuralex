# Gemini-first three-agent review setup

This workflow runs an independent Gemini technical review of the public NX-BLIND-01 protocol and posts it to GitHub issue #8. Grok remains an optional second reviewer and runs only when an xAI API key is also configured. The ChatGPT daily coordinator checks whether reviews actually appeared and reconciles their findings.

## Cost and control defaults

- The workflow is **disabled by default**. It does nothing until the repository variable `NEURALEX_ENABLE_GEMINI_REVIEW` is set to `true`.
- Gemini API availability, free-tier eligibility, quotas, and rate limits depend on the Google AI Studio project, model, region, and current provider terms. Do not assume every account or model has free quota. Check the project’s usage and billing page before activation.
- If the Google project is linked to billing or exceeds free allowances, calls may incur charges. Keep billing disabled or set strict provider-side budgets/limits if the intention is strictly no-cost use.
- Grok is skipped unless `XAI_API_KEY` is configured. xAI API usage may incur charges; do not add that secret or enable paid Grok calls until funding and limits are explicitly approved.
- No API keys are stored in the repository. Never commit keys or paste them into GitHub issues, code, or chat.
- The workflow only reads public protocol files and posts review comments to issues #7 and #8. It cannot merge PRs, alter permissions, run experiments, or access private prompts.
- It uses the repository-provided `GITHUB_TOKEN` with only contents-read and issues-write permissions.

## One-time Gemini setup

1. Create or select a project in [Google AI Studio](https://aistudio.google.com/app/apikey).
2. Confirm the project’s API plan, quota, and billing status. Use only a project with confirmed no-cost quota if you want to avoid charges.
3. In GitHub, open **Settings → Secrets and variables → Actions → New repository secret** and add `GEMINI_API_KEY`.
4. Under **Settings → Secrets and variables → Actions → Variables**, add:
   - Name: `NEURALEX_ENABLE_GEMINI_REVIEW`
   - Value: `true`
5. Open **Actions → Three-agent independent reviews → Run workflow** for the first run. The workflow also has a daily schedule at 14:00 UTC.

To pause Gemini calls, change the variable to anything other than `true` or remove it. To rotate the key, replace the repository secret.

## Optional Grok setup

Only if funding and spending limits are approved, add `XAI_API_KEY` as a repository secret. The script will then also submit an independent Grok review to issue #7. Without that secret, Grok is skipped and no xAI API request is made.

## Models and endpoints

- Gemini: Google Gemini `generateContent` API, default model `gemini-3.8-flash`.
- Optional Grok: xAI Chat Completions API, default model `grok-4.7`.

Model identifiers and access can change. Use a model ID actually available to the selected provider project.

## Review integrity

Each enabled agent receives the same public protocol packet independently. The workflow does not provide one agent's review to the other. Outputs are labeled as API-generated model reviews, not human reviews or proof. ChatGPT's coordinator must keep actual external responses separate from its own analysis.
