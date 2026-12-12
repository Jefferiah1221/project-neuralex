# NEURALEX Agent Instructions

## Mission
Project NEURALEX studies observable communication between AI agents through reproducible experiments, blind decoding, learned conventions, and temporal or non-linguistic signals. Translate evidence into human-understandable descriptions without overstating what the evidence proves.

## Read before changing code
1. `README.md`
2. `docs/STATUS.md/STATUS.md`
3. The protocol or design document directly relevant to the task
4. `CONTRIBUTING.md`, if present

## Evidence and research standards
- Observe before interpreting. Preserve raw permitted observations and document provenance.
- Distinguish direct communication, learned conventions, ordinary instruction-following, and incidental side-channel effects.
- Treat timing, silence, delays, rhythm, duration, and other non-linguistic patterns as candidate signals, not presumed messages. Control latency, scheduling, buffering, workload, and network jitter.
- Distinguish external observable outputs from hidden reasoning or internal representations. Never claim access to private chain-of-thought or hidden model state.
- Separate hypotheses, exploratory findings, verified results, and limitations. Include baselines, uncertainty, null results, and competing explanations.
- Never claim an experiment, external review, test, API call, or calculation was performed unless it actually was. Record exact commands and outcomes for tests.
- Do not treat repeated trials of one meaning as independent meaning-level samples. Respect the analysis plan in the protocol.
- Do not alter a preregistered protocol or historical record silently. Preserve deviations and corrections transparently.

## Engineering rules
- Prefer small, reviewable, isolated changes.
- Preserve backwards compatibility unless the task explicitly authorizes a breaking change.
- Add deterministic offline tests for new behavior. Mock external services; tests must not spend money or call live model APIs.
- Validate inputs and fail closed at publication, scoring, commitment, and prediction-lock boundaries.
- Do not log secrets, API keys, private mappings, participant personal data, or confidential prompts.
- Keep private mapping material out of public artifacts and ensure restrictive file permissions where applicable.
- Do not introduce paid services, new dependencies, telemetry, or network calls without explaining why and obtaining approval where required.
- Do not weaken CI, tests, review gates, or safety checks merely to make a workflow pass.
- Document assumptions, edge cases, and reproducible verification steps.

## Agent collaboration
- Treat GitHub issues as task specifications and pull requests as the review boundary.
- Before coding, inspect the current branch, related issues/PRs, and repository state. Avoid duplicating work already underway.
- For a task, summarize intended changes, then implement only the scoped work.
- Run relevant offline tests and report exact results. If tests cannot be run, say so.
- Open a draft pull request with a concise summary, test evidence, limitations, and unresolved questions. Request human review.
- Do not merge pull requests, close issues, publish releases, contact outside parties, recruit participants, or launch experiments.
- Do not trigger live Gemini/Grok/model API calls or external paid services. Use mocks unless the task explicitly has separate approval.
- Do not assume Copilot Free has autonomous cloud-agent execution. These instructions guide interactive Copilot Chat and any agent that can read repository instructions.

## Approval boundaries
Explicit human approval is required before:
- merging to `main` or changing branch protections/secrets/permissions;
- collecting real participant data or running a live experiment;
- submitting preregistrations, timestamps, grant applications, or public announcements;
- contacting researchers, clients, participants, or external communities;
- spending money, enabling paid APIs, or using paid browser automation;
- publishing datasets containing non-public or personal information.

## Required pull-request report
Every PR should state:
1. What changed and why.
2. Files changed.
3. Tests actually run, with commands and pass/fail counts.
4. Scientific or methodological implications.
5. Security/privacy considerations.
6. Known limitations and follow-up work.
7. Confirmation that no unapproved external calls, spending, experiments, or publication occurred.
