# NEURALEX Agent Task Queue

This is a prioritized, no-capital engineering and research-readiness queue. It is a planning document, not authorization to run experiments, contact people, call paid APIs, publish externally, or merge changes.

## Working rules
- Take the highest-priority unblocked task that is not already being handled in an open issue or pull request.
- Work on a branch and submit a draft PR. Never merge.
- Use offline tests and mocks. No paid services or live model API calls.
- Report evidence and uncertainty; do not claim work that was not performed.
- Keep private mapping files, credentials, participant information, and confidential material out of public commits.

## Priority queue

### P0 — Upgrade receiver filesystem confinement
**Task:** Strengthen the current Linux UID + network-namespace isolation to a restricted container or mount namespace.
- Keep the sender mapping and answer key in a separate mode-0700 directory not mounted into the receiver.
- Make receiver input read-only and expose only a dedicated output location.
- Add bounded CPU, memory, process-count, and file-size limits.
- Prevent writes to shared temporary locations and other host paths.
- Add adversarial tests for environment leakage, path traversal, symlinks, unexpected packet fields, oversized output, and altered prediction files.
- Keep the fail-closed behavior when the required OS isolation cannot be established.

### P0 — Upgrade receiver filesystem confinement
**Task:** Strengthen the current Linux UID + network-namespace isolation to a restricted container or mount namespace.
- Keep sender mapping and answer key in a separate mode-0700 directory not mounted into the receiver.
- Expose receiver input read-only and a dedicated output location.
- Add cgroup CPU, memory, process-count, and I/O limits.
- Prevent writes to shared temporary locations and other host paths.
- Add adversarial tests for environment leakage, path traversal, symlinks, oversized output, and altered prediction files.
- Keep fail-closed behavior if required OS isolation cannot be established.

### P1 — Add full JSON Schema validation
**Task:** Validate receiver packets, Rosetta entries, and the synthetic example against the declared JSON Schemas.
- Reject unknown fields, malformed nested objects, invalid hashes, and invalid date-time fields.
- Keep CI offline and deterministic; use a vetted validator only if dependency policy allows.

### P1 — Validate Rosetta records automatically
**Task:** Add offline tests for the Rosetta JSON Schema and synthetic example.
- Validate required fields, enumerations, types, confidence ranges, hashes, and date-time fields.
- Reject unknown fields and malformed records.
- Use a vetted schema validator only if dependency policy allows; otherwise document the standard-library structural validation.

### P1 — Draft NX-AI-01 preregistration-ready protocol
**Task:** Define the future live AI-agent experiment without launching it.
- Specify sender, receiver, auditor, provider/model metadata, prompts, decoding settings, context reset, training/test split, scoring unit, and baseline.
- Define controls for shared priors, prompt leakage, memorization, ordinary instruction-following, and side channels.
- Define cross-family replication and sample-size limitations.
- Do not submit or timestamp the draft.

### P1 — Independent protocol review readiness
**Task:** Map each NX-BLIND-01 claim to the exact implementation/test that supports it.
- Include split count/connectivity, token-role identifiability, order balance, candidate-set inference, tie handling, chance baseline, hash selection, commitment canonicalization, and prediction-lock sequence.
- Track issues #7 (Grok) and #8 (Gemini); do not call either API or claim a review is complete.

### P2 — Machine-native signal inventory
**Task:** Create a taxonomy and capture schema for tokens, structured payloads, numerical representations, timing, tool/action traces, and authorized multimodal outputs.
- Distinguish observable signals from inaccessible private model internals.
- Document provenance, normalization, and likely confounds.

### P2 — Synthetic timing-signal test design
**Task:** Draft a non-executing design note for NX-TEMP that separates candidate temporal information from ordinary latency, scheduling, buffering, workload, and jitter.
- Define observable variables, controls, null models, and receiver-response criteria.
- Do not run timing experiments or collect live traces.

## Completed in this draft PR
- AI-first architecture and agent role contracts.
- Receiver packet and Rosetta entry schemas plus synthetic example.
- Agent isolation threat model.
- Offline NX-AI-01 sender → isolated receiver → prediction lock → auditor harness.
- Two algorithmically distinct baseline decoders, each in a separate unprivileged process and Linux network namespace; separate prediction locks verified before comparison.
- Resource limits for CPU, address space, process count, file size, open files, and core dumps; receiver-private TMPDIR.
- Private-file access probe, no-training and shuffled-label controls, cross-seed decoder agreement, tamper detection, and write-once prediction locks.
- CI integration test added; final pass/fail status must be taken from the current GitHub Actions run.

## Currently tracked work — do not duplicate
- Draft PR #13: AI-first architecture, agent instructions, task queue, schemas, isolation threat model, and initial offline NX-AI-01 harness.
- Draft PR #14: offline NX-BLIND-01 synthetic end-to-end rehearsal. Its synthetic oracle knows the mapping and validates plumbing only; it is not an AI receiver.
- Issue #7: Grok independent adversarial review request. It remains an external review request, not evidence of a completed review.
- Issue #8: Gemini independent technical/statistical verification request. A previous response was incomplete; do not count it as a completed review or trigger another API call without separate approval.
- Draft PR #6: three-agent coordination charter. Review its scope before proposing overlapping governance documentation.

## Definition of done
A task is complete only when its deliverable is committed on a branch, relevant offline tests pass (or failures are clearly documented), the PR describes limitations, and a reviewer can reproduce the result.
