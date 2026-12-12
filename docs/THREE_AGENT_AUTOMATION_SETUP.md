# Three-agent API worker setup

This workflow lets Grok and Gemini independently review the public NX-BLIND-01 protocol and post their own outputs to GitHub issues #7 and #8. The existing ChatGPT daily coordinator checks those findings and reconciles them.

## Important cost and control defaults

- The workflow is **disabled by default**. It does nothing until the repository variable `NEAURALEX_ENABLE_PAID_AGENTS` is set to `true`.
- Once enabled, it calls the xAI and Google Gemini APIs once per day. Those API calls may incur charges under the respective provider accounts. Set provider-side budgets/usage limits before enabling.
- No API keys are stored in the repository. Never commit keys or paste them into GitHub issues, code, or chat.
- The workflow only reads public protocol files and posts review comments to issues #7 and #8. It cannot merge PRs, alter permissions, run experiments, or access private prompts.
- It uses the repository-provided `GITHUB_TOKEN` with only contents-read and issues-write permissions.

## One-time setup

1. Create an xAI API key in the [xAI console](https://console.x.ai/).
2. Create a Gemini API key in [Google AI Studio](https://aistudio.google.com/app/apikey).
3. In the GitHub repository, open **Settings → Secrets and variables → Actions → New repository secret** and add:
   - `XAI_API_KEY`
   - `GEMINI_API_KEY`
4. Under **Settings → Secrets and variables → Actions → Variables**, add:
   - Name: `NEAURALEX_ENABLE_PAID_AGENTS`
   - Value: `true`
5. Open **Actions → Three-agent independent reviews → Run workflow** for the first run. The workflow also has a daily schedule at 14:00 UTC.

To pause paid model calls, change the variable to anything other than `true` or remove it. To rotate a key, replace the corresponding repository secret.

## Models and endpoints

- Grok: xAI Chat Completions API, default model `grok-4.7`.
- Gemini: Gemini `generateContent` API, default model `gemini-3.8-flash`.

Model identifiers can change or may not be enabled for every account. Update the workflow environment values if the provider console shows different available model IDs.

## Review integrity

Each agent receives the same public protocol packet independently. The workflow does not provide one agent's review to the other. Outputs are explicitly labeled as API-generated model reviews, not human reviews or proof. The agents are instructed not to claim tests they did not perform. ChatGPT's coordinator must keep actual external responses separate from its own analysis.
