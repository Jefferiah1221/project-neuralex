# NEURALEX Agent Task Queue

This is a prioritized, no-capital engineering and research-readiness queue. It is a planning document, not authorization to run experiments, contact people, call paid APIs, publish externally, or merge changes.

## Working rules
- Take the highest-priority unblocked task that is not already being handled in an open issue or pull request.
- Work on a branch and submit a draft PR. Never merge.
- Use offline tests and mocks. No paid services or live model API calls.
- Report evidence and uncertainty; do not claim work that was not performed.
- Keep private mapping files, credentials, participant information, and confidential material out of public commits.

## Priority queue

### P0 — Independent container-security review and final confinement hardening
**Task:** Review the new Docker boundary before any untrusted receiver code or live model adapter.
- Implemented: read-only container root, `--network none`, unprivileged UID/GID, dropped capabilities, no-new-privileges, separate read-only input and writable output mounts, private tmpfs, and CPU/memory/process/file-size/open-file limits.
- Sender mapping and answer key are not mounted into the receiver.
- Record the container image ID in every run.
- Remaining: pin and audit the base image digest, add storage I/O quotas, review Docker daemon/seccomp configuration, and obtain independent security review.
- Keep fail-closed behavior if Docker or the expected image is unavailable; do not add a weaker fallback.

### P1 — Full JSON Schema validation
**Status: Complete in PR #13**
- Added pinned `jsonschema[format]` development dependency.
- Added Draft 2020-12 meta-schema checks for both published schemas.
- Added receiver-packet and synthetic Rosetta example conformance tests.
- Added negative tests for unexpected fields, malformed nested values, confidence bounds, and invalid RFC 3339 date-time values.
- CI installs the pinned dependency and runs the schema tests offline after installation.


### P1 — Draft NX-AI-01 preregistration-ready protocol
**Status: Draft completed in PR #13**
- `docs/NX_AI_01_PREREGISTRATION_DRAFT.md` specifies Tier A black-box in-context and Tier B trainable-agent options, information boundaries, signal scope, controls, randomization, metadata, analysis, stopping rules, and replication.
- It remains a draft: no tier, model, sample size, success threshold, or live schedule has been frozen.
- Do not submit or timestamp without explicit authorization.

### P1 — Obtain complete independent review of exact source revisions
**Task:** Obtain complete technical, security, statistical, and scientific review of NX-BLIND-01, NX-AI-01, and PR #15.
- Review brief: `docs/reviews/INDEPENDENT_REVIEW_BRIEF.md`.
- The updated workflow checks out main and the exact branches for PRs #13–#15 and records their commit SHAs.
- Gemini can be run by manual workflow dispatch when its Actions secret is configured.
- Grok is explicitly opt-in because xAI API use may incur charges.
- Copilot Free does not include premium PR code review. A repository-scoped Copilot Free Chat prompt is prepared at `docs/reviews/COPILOT_FREE_CHAT_REVIEW_PROMPT.md`; it still requires an interactive user session.
- No complete external findings are currently available. Do not treat the earlier partial Gemini response as complete.
- ChatGPT's static audit is internal analysis, not an external review.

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
- Two algorithmically distinct baseline decoders, each in a separate unprivileged Docker container with no network, read-only root, separate read-only input and writable output mounts, bounded resources, and recorded image ID; separate prediction locks verified before comparison.
- Resource limits for CPU, address space, process count, file size, open files, and core dumps; receiver-private TMPDIR.
- Private-file access probe, no-training and shuffled-label controls, cross-seed decoder agreement, tamper detection, and write-once prediction locks.
- PR #15 adds exact test-ID validation, private sender-side expected-signal manifests, and raw token-pair matching before prediction locking.
- CI integration test added; final pass/fail status must be taken from the current GitHub Actions run.

## Currently tracked work — do not duplicate
- Draft PR #13: AI-first architecture, agent instructions, task queue, schemas, isolation threat model, and dual-decoder offline NX-AI-01 harness with OS-level UID/network isolation and resource limits.
- Draft PR #14: offline NX-BLIND-01 synthetic end-to-end rehearsal. Its synthetic oracle knows the mapping and validates plumbing only; it is not an AI receiver.
- Draft PR #15: hardens NX-BLIND-01 prediction locks with exact test trial IDs, header allowlisting, private output-directory checks, and sender-schedule token-pair verification.
- Issue #7: Grok independent adversarial review request. It remains an external review request, not evidence of a completed review.
- Issue #8: Gemini independent technical/statistical verification request. A previous response was incomplete; do not count it as a completed review or trigger another API call without separate approval.
- Draft PR #6: three-agent coordination charter. Review its scope before proposing overlapping governance documentation.

## Definition of done
A task is complete only when its deliverable is committed on a branch, relevant offline tests pass (or failures are clearly documented), the PR describes limitations, and a reviewer can reproduce the result.
