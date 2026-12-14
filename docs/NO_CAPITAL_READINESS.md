# NEURALEX No-Capital Readiness Plan

**Purpose:** Complete the research and engineering preparation that can be done without purchasing compute, paid API access, or services.
**Status:** Working checklist. This document does not authorize recruitment, public outreach, preregistration, or data collection.

## Readiness objective

Reach a point where the next stage can begin with:
- an independent participant or operator who has agreed to the protocol;
- an approved, frozen protocol and analysis plan;
- a safe private mapping and prediction-lock procedure;
- tested offline tools and complete documentation.

No paid agent API is required for the first NX-BLIND-01 pilot. The pilot can use two separately operated, fresh sessions on services and access tiers that the operators already lawfully have. Any provider-specific terms, quotas, data handling, and session-isolation limits must be checked before use.

## Work that can be completed without capital

### Engineering
- [x] Add offline validation for independent reviewer responses.
- [x] Reject Gemini responses that do not finish with `STOP`.
- [x] Require a complete review structure before any issue comment is posted.
- [x] Preserve raw provider response and validation diagnostics as a short-retention workflow artifact.
- [x] Add an offline Python test workflow that does not call external model APIs.
- [x] Add deterministic NX-BLIND-01 split enumeration and selection.
- [x] Add an order scheduler with exactly two AB and two BA presentations per meaning.
- [x] Add descriptive scoring with ties counted incorrect for the per-meaning plurality endpoint.
- [x] Commit jointly to the private order and mapping, with a separate private nonce.
- [x] Add offline prediction-lock validation for 32-row receiver CSVs and private canonical lock receipts.
- [x] Confirm all automated tests pass on the pull request (44 tests passed in the latest code test run).
- [ ] Review the code and workflow changes; merge only after explicit owner approval.

### Research protocol
- [x] Define the narrow research question and claim boundaries.
- [x] Define training/held-out split construction and the 72-candidate enumeration rule.
- [x] Define per-meaning order balancing and presentation counts.
- [x] Define mapping commitment and reveal procedure.
- [x] Define the 32 training and 32 test presentations.
- [x] Define the plurality rule, tie handling, baselines, and descriptive-only pilot analysis.
- [x] Cross-check the 72-split count against the independent Hamiltonian-cycle formula and recompute the SHA-256 selection index in tests.
- [ ] Obtain an independent human review of the split implementation and selected split.
- [ ] Have an independent reviewer examine identifiability, leakage, and scoring.
- [ ] Freeze the final protocol and analysis plan before any data collection.

### Trial operations
- [ ] Confirm sender and receiver are operated separately.
- [ ] Confirm fresh sessions and document what isolation can and cannot guarantee.
- [x] Draft participant consent and data-handling language.
- [ ] Agree on participant consent, data retention, and publication scope.
- [x] Draft a prediction-lock receipt template and data-separation schema.
- [x] Document OpenTimestamps proof generation/verification and OSF preregistration as no-capital options.
- [x] Unit-test the prediction-lock utility with a synthetic 32-row CSV and private output files.
- [ ] Test the OpenTimestamps workflow on a non-sensitive synthetic file and verify the completed proof.
- [x] Prepare sender, receiver-prediction, and deviation log templates.
- [x] Run an end-to-end synthetic-oracle dry-run of split, schedule, signal construction, and scoring (plumbing check only; not experimental evidence).
- [x] Unit-test the receiver prediction CSV and lock receipt with synthetic data.
- [ ] Dry-run the sender log, receiver log, scoring worksheet, and timestamp proof as one complete synthetic packet.
- [ ] Test the private mapping generator on a local machine; confirm the private file stays outside Git and cloud-synced folders.
- [x] Draft sender/receiver operator instructions and stop conditions.
- [ ] Dry-run the operator guide and prepare a deviation log.
- [x] Draft stop conditions for leakage, consent, safety, platform, and data-integrity failures.
- [ ] Approve the final stop rule with the independent reviewer and participant.
- [ ] Create and verify OpenTimestamps proofs for the frozen protocol, public sender commitment, and locked predictions when a real trial is approved.
- [ ] Choose an appropriate public registry and submit the final protocol before collection, if feasible.

### Independent review and collaboration
- [ ] Obtain an independent technical review of the protocol without revealing the private mapping.
- [x] Prepare, but do not send, a neutral invitation draft for a blind decoder.
- [ ] Preserve disagreements between reviewers rather than forcing consensus.
- [ ] Do not treat model-generated reviews as human approval or evidence of experimental success.
- [ ] Keep Grok inactive unless lawful no-cost access is available or separate funding and explicit spending approval are obtained.

## First experiment release gate

Do not begin NX-BLIND-01 until every item below is complete:

1. The code PR is reviewed and approved; CI is green.
2. The 72 valid splits are independently reproduced.
3. A public split seed and selected split are frozen.
4. The symbol inventory is finalized and checked for display/accessibility issues.
5. Private schedule and mapping generation, file permissions, commitment verification and replay after lock are tested.
6. Sender/receiver roles, fresh-session controls, and authorized channel are documented.
7. The trial schedule, prediction lock, log, scoring, exclusions, and stop rules are dry-run with synthetic data.
8. An independent reviewer has assessed the final protocol.
9. Consent and data-publication scope are agreed.
10. The final protocol and analysis plan are timestamped before the first signal.

A failed gate means pause and correct the design; it is not a reason to bypass a control.

## Capital boundary

Capital is not needed to finish the preparation above. It may become useful later for:
- paid model/API access or larger-scale independent replications;
- dedicated compute, hosting, and data storage;
- participant compensation or external statistical review;
- legal, privacy, or administrative support if the project expands.

Do not incur these costs until a specific need, budget, and funding source are documented and explicitly approved. Free-tier access is not guaranteed and must never be represented as a permanent entitlement.

## Current scientific status

NX-BLIND-01 remains a proposed pilot. No data have been collected under this protocol, no independent blind decoder has validated it, and no result should be described as evidence of a newly discovered machine language. A successful pilot would support only the narrow claim that a receiver generalized an assigned convention to held-out combinations under the tested conditions.
