# NEURALEX Three-Agent Coordination Charter

**Status:** Proposed operating charter for project-director review  
**Version:** 1.0  
**Date:** 2026-12-11

## Purpose
Coordinate ChatGPT, Grok, and Gemini as complementary research roles. Independent critique and reproducibility should improve rigor; apparent consensus is not proof.

## Roles
- **ChatGPT — Research coordinator:** maintain backlog, task briefs, evidence ledger, protocol versions, synthesis, and decision log; check claims against sources and tests.
- **Grok — Independent challenger:** independently identify alternative explanations, overlooked confounds, counterexamples, and overclaims.
- **Gemini — Independent verifier:** independently reproduce calculations and inspect methods, code, statistics, controls, and reproducibility gaps.

These are assigned functions, not claims that a service is continuously available or that its models are independent. Never simulate a review or claim an agent responded unless its actual response is recorded.

## Standard task cycle
1. Freeze a bounded task packet identifying the question, scope, source/version, and deliverable.
2. Obtain independent initial analyses from Grok and Gemini where access permits.
3. Have each challenge the other's findings where practical.
4. Reproduce calculations, code, and empirical claims against source material or executable tests.
5. Integrate results while preserving disagreements and uncertainty.
6. Revise and re-review material changes.
7. Escalate reserved decisions to the project director.

## Shared workspace
The GitHub repository is the canonical project record. Use issues for task briefs and blockers, branches for working drafts, and pull requests for reviewable changes. Each task should record its ID, question, owner, exact materials/version, sources, method, deliverable, results (including null/failed results), limitations, dissent, reproduction steps, tests, and status.

Never put credentials, personal data, private prompts, hidden reasoning, or confidential information in repository materials. Concise reasoning summaries, citations, calculations, and reproducible artifacts are sufficient; never request private chain-of-thought.

## Standing permissions for routine work
Without asking for each routine step, the coordinator may:
- Read and analyze public or project-authorized research materials.
- Draft and revise research notes, protocols, code, tests, and documentation.
- Create task briefs and assign analytical work to the three roles.
- Run non-destructive tests and simulations.
- Create working branches, draft pull requests, and project GitHub issues.
- Request critique, correction, and re-review.
- Record disagreements, uncertainty, null results, and limitations.

## Reserved actions requiring explicit project-director approval
- Spending money, purchasing compute, starting paid services, or funding wallets.
- Banking, payments, credit, tax, legal, identity, or account-ownership actions.
- Creating accounts, granting permissions, sharing credentials, or connecting new services.
- Contacting people or organizations on the project's behalf, making public commitments, or submitting applications.
- Publishing final research claims or datasets externally.
- Merging pull requests into `main`, changing repository security settings, or deleting project history/data.
- Any action exposing private or sensitive information.

A draft pull request is not permission to merge. A passing test is not permission to publish.

## Independence and evidence rules
- Treat every agent output as analysis, not ground truth.
- Do not count repeated outputs from one model/session as independent replications.
- Disclose shared model-family, training-data, tool, and operator dependencies when known.
- Separate observations, calculations, interpretations, and speculation.
- Preserve raw authorized observations and reviewed versions.
- Record dissent; do not manufacture consensus.
- Do not infer consciousness, intent, or hidden communication from opaque outputs without operational evidence and controls.

## Availability and automation limits
This charter does not itself enable always-on agents, background execution, direct agent-to-agent messaging, or guaranteed access to Grok/Gemini. Work can proceed only when the relevant service is available and authenticated through an authorized interface, or when an authorized response is supplied. If blocked, rate-limited, or payment-gated, pause that part and continue no-cost work within scope. Do not bypass access controls or incur charges.

## Reporting to the project director
At meaningful checkpoints report: completed work and artifact links; tests actually run; independent reviews actually received; disagreements and unresolved risks; and any decision requiring approval.

**North star:** Move routine research forward without unnecessary interruptions while keeping authority, money, identity, publication, and irreversible decisions under human control.
