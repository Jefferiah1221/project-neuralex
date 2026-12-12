# NEURALEX Agent Task Queue

This is a prioritized, no-capital engineering and research-readiness queue. It is a planning document, not authorization to run experiments, contact people, call paid APIs, publish externally, or merge changes.

## Working rules
- Take the highest-priority unblocked task that is not already being handled in an open issue or pull request.
- Work on a branch and submit a draft PR. Never merge.
- Use offline tests and mocks. No paid services or live model API calls.
- Report evidence and uncertainty; do not claim work that was not performed.
- Keep private mapping files, credentials, participant information, and confidential material out of public commits.

## Priority queue

### P0 — Build an offline AI-agent harness
**Task:** Implement mock sender, receiver, and auditor adapters that exercise the blind-decoding flow without network access.
- Use the receiver packet contract in `schemas/receiver-packet.schema.json`.
- Ensure the receiver cannot access the private mapping, sender prompt, or answer key through its supplied input.
- Add tests for leakage attempts through unexpected fields, prompts, files, environment, logs, and shared state; document which boundaries are structurally enforced versus only audited.
- Include no-training and shuffled-label controls in fixture design.
- Require prediction locking before reveal and keep raw predictions immutable.
- Deliver: reproducible offline tests and a sample synthetic run clearly labeled as plumbing-only.
- Guardrail: no live model API calls, paid services, real trial, or public dataset release.

### P1 — AI-native protocol design (NX-AI-01)
**Task:** Draft a versioned AI-agent blind-decoding protocol rather than silently repurposing NX-BLIND-01.
- Define task space, sender/receiver separation, training/test split, receiver knowledge, scoring unit, baselines, and sample-size limitations.
- Specify model/provider/version, prompt version, decoding settings, context reset, and cross-family replication requirements.
- Define controls for shared priors, prompt leakage, memorization, instruction-following, and side channels.
- Deliver: protocol draft and preregistration-ready analysis plan, without submitting it.

### P1 — Rosetta knowledge-base validation
**Task:** Validate the JSON Schema and synthetic example, then add automated offline validation tests.
- Store raw signal references, context, model identities, candidate function, evidence, functional translation, confidence, alternatives, replication, provenance, and status.
- Keep hypothesis, decoded, replicated, and translated states distinct.
- Deliver: schema validation tests and additional synthetic fixtures.

### P1 — Independent protocol review readiness
**Task:** Prepare a reviewer-friendly technical checklist and map each NX-BLIND-01 claim to the exact implementation/test that supports it.
- Include split count/connectivity, token-role identifiability, order balance, candidate-set inference, tie handling, chance baseline, hash selection, commitment canonicalization, and prediction-lock sequence.
- Track outstanding reviews represented by issues #7 (Grok) and #8 (Gemini); do not call either API or claim a review is complete.

### P2 — Machine-native signal inventory
**Task:** Create a taxonomy and capture schema for tokens, structured payloads, numerical representations, timing, tool/action traces, and authorized multimodal outputs.
- Distinguish observable signals from inaccessible private model internals.
- Document provenance, normalization, and likely confounds.
- Deliver: signal taxonomy and offline validation tests.

### P2 — Synthetic timing-signal test design
**Task:** Draft a non-executing design note for NX-TEMP that separates candidate temporal information from ordinary latency, scheduling, buffering, workload, and jitter.
- Define observable variables, controls, null models, and receiver-response criteria.
- Do not run timing experiments or collect live traces.

### P2 — Repository onboarding and maintenance
**Task:** Review README links, contribution guidance, status documents, and task labels for consistency.
- Correct broken paths and stale claims only when verified.
- Add contributor setup and offline test instructions if missing.

## Currently tracked work — do not duplicate
- Draft PR #13: AI-first architecture, agent instructions, task queue, schemas, and isolation threat model.
- Draft PR #14: offline NX-BLIND-01 synthetic end-to-end rehearsal. Its synthetic oracle knows the mapping and validates plumbing only; it is not an AI receiver.
- Issue #7: Grok independent adversarial review request. It remains an external review request, not evidence of a completed review.
- Issue #8: Gemini independent technical/statistical verification request. A previous response was incomplete; do not count it as a completed review or trigger another API call without separate approval.
- Draft PR #6: three-agent coordination charter. Review its scope before proposing overlapping governance documentation.

## Definition of done
A task is complete only when its deliverable is committed on a branch, relevant offline tests pass (or failures are clearly documented), the PR describes limitations, and a reviewer can reproduce the result.
