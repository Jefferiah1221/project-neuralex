# NEURALEX Agent Task Queue

This is a prioritized, no-capital engineering and research-readiness queue. It is a planning document, not authorization to run experiments, contact people, call paid APIs, publish externally, or merge changes.

## Working rules
- Take the highest-priority unblocked task that is not already being handled in an open issue or pull request.
- Work on a branch and submit a draft PR. Never merge.
- Use offline tests and mocks. No paid services or live model API calls.
- Report evidence and uncertainty; do not claim work that was not performed.
- Keep private mapping files, credentials, participant information, and confidential material out of public commits.

## Priority queue

### P0 — Establish reproducible baseline
**Task:** Run a synthetic end-to-end NX-BLIND-01 dry run from the current `main` code, using synthetic-only mappings and mock receiver predictions.
- Verify schedule generation, split selection, signal construction, prediction lock, scoring, and commitment verification as one documented flow.
- Add or repair deterministic integration tests where needed.
- Confirm generated artifacts contain no private mapping or secret material.
- Deliver: commands, environment, test counts, sample synthetic output, and any defects.
- Guardrail: no human participants, external AI APIs, real trial mapping, public upload, or preregistration.

### P1 — Independent protocol review readiness
**Task:** Prepare a reviewer-friendly technical checklist and map each NX-BLIND-01 claim to the exact implementation/test that supports it.
- Include split count/connectivity, token-role identifiability, order balance, candidate-set inference, tie handling, chance baseline, hash selection, commitment canonicalization, and prediction-lock sequence.
- Track the outstanding independent reviews already represented by issues #7 (Grok) and #8 (Gemini); do not call either API or claim a review is complete.
- Deliver: traceability table and explicit unresolved items.

### P1 — Symbol accessibility and rendering audit
**Task:** Inspect the eight proposed visual tokens across common fonts/renderers and document ambiguity, fallback glyphs, screen-reader labels, and copy/paste integrity.
- Prefer text labels or accessible metadata alongside symbols.
- Use offline/static checks; do not collect participant data.
- Deliver: accessibility findings and recommendations.

### P2 — Repository onboarding and maintenance
**Task:** Review README links, contribution guidance, status documents, and task labels for consistency.
- Correct broken paths and stale claims only when verified.
- Add contributor setup and offline test instructions if missing.
- Deliver: clean onboarding path for a new volunteer developer.

### P2 — Synthetic timing-signal test design
**Task:** Draft a non-executing design note for NX-TEMP that separates candidate temporal information from ordinary latency, scheduling, buffering, workload, and jitter.
- Define observable variables, controls, null models, and receiver-response criteria.
- Do not run timing experiments or collect live traces.
- Deliver: design note and testable hypotheses.

## Currently tracked work — do not duplicate
- Issue #7: Grok independent adversarial review request. It remains an external review request, not evidence of a completed review.
- Issue #8: Gemini independent technical/statistical verification request. A previous response was incomplete; do not count it as a completed review or trigger another API call without separate approval.
- Draft PR #6: three-agent coordination charter. Review its scope before proposing overlapping governance documentation; do not merge it.
- Other open issues/PRs must be checked before starting a task.

## Definition of done
A task is complete only when its deliverable is committed on a branch, relevant offline tests pass (or failures are clearly documented), the PR describes limitations, and a human reviewer can reproduce the result.