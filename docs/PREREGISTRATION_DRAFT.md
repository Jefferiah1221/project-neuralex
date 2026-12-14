# NX-BLIND-01 Preregistration Draft

**Status:** Draft for independent review. Not submitted to a registry. No data collection is authorized by this document alone. Candidate registry: [OSF Registries](https://help.osf.io/article/330-create-a-preregistration); verify current templates and public/embargo settings before submission.

## Study identification
- Protocol: NX-BLIND-01, Revision 3 with analysis clarification.
- Branch: NX-LANG.
- Design: one sender / one receiver, assigned opaque token convention, labeled training and held-out compositional test.
- Planned sample: 8 held-out meaning types × 4 presentations = 32 test presentations; 8 training meaning types × 4 presentations = 32 training presentations.

## Research question
Can a receiver infer an assigned one-token-per-attribute mapping from labeled examples and decode previously unseen combinations of familiar attribute values?

## Hypothesis and claim boundary
Exploratory hypothesis: the receiver will decode held-out combinations above simple baselines. This pilot is descriptive, not a confirmatory test. A positive result supports only generalization of an assigned convention under the specified task conditions.

## Design and randomization
Use the 4×4 meaning space and the deterministic 72-split selection procedure in the experiment protocol. Use a newly generated random bijection from eight opaque symbols to eight attribute values. For each meaning, four presentations are made; exactly two use A-then-B and two B-then-A, with assignment randomized. Randomize presentation order separately for training and test.

## Blinding and information control
Publish the split and the combined sender commitment before training. Only the sender holds the mapping, order seed, nonce and trial schedule until the prediction lock. The receiver operator receives only the task instructions, labeled training exchanges, and unlabeled test signals. Lock the receiver's 32 predictions before revealing either private file. The auditor must replay both schedules and verify the original commitment before scoring. Timestamp the exact prediction file and wait for an independently verifiable OpenTimestamps proof before reveal; see the [timestamping plan](NX_BLIND_01_TIMESTAMPING.md). Record any suspected leakage as a protocol deviation.

## Outcomes
1. Presentation-level exact-match accuracy (32 rows).
2. Per-meaning plurality prediction across four repeats, ties for the highest count scored incorrect (8 meaning types).
3. Per-meaning four-vote pattern and exact-match proportion.
4. Descriptive secondary outcomes listed in the protocol.

## Baselines
- Per-presentation uniform exact-guess baseline: 1/8 = 12.5%.
- Secondary reference only: 1/16 = 6.25% if the candidate held-out set is not known or inferable.
- Four-repeat plurality mathematical reference: for a fixed true meaning, the probability it is the unique plurality winner is 281/4,096 ≈ 6.86% under four independent uniform guesses over eight candidates, with ties scored incorrect. The probability that some candidate is the unique plurality winner is 281/512 ≈ 54.88%; that is not the probability of a correct prediction. This is not a calibrated null for correlated model outputs.
- Report simple baselines and full vote patterns; do not treat 32 rows or eight meaning types as independent model replications.

## Exclusions and stopping
No early stopping for apparent success. Stop only for consent, safety, platform, or data-integrity reasons. Mark the run inconclusive if the split is invalid, the mapping, order seed, schedule or trial labels leak, predictions are not locked before reveal, or delivery failures materially compromise planned trials. Retain all records and report exclusions with reasons. Do not silently replace trials.

## Analysis
Descriptive only. Report raw counts, per-meaning outcomes, order-stratified outcomes, confusion matrix, and confidence descriptively. No row-level binomial test, no confirmatory p-value, and no inferential claim from the eight held-out meaning types.

## Deviations
Record every deviation with timestamp, affected trial IDs, cause, and disposition. Do not amend this draft after data collection begins; create a dated amendment and preserve this version.

## Readiness checklist
- [ ] Independent scientific review completed and documented.
- [ ] Final protocol and analysis plan timestamped with a completed OpenTimestamps proof.
- [ ] OSF Registry public/embargo choice reviewed and preregistration submitted before collection.
- [ ] Split seed and selected split independently recomputed.
- [ ] Private order and mapping generation, combined commitment and post-lock replay tested.
- [ ] Sender/receiver operator separation confirmed.
- [ ] Prediction-lock format and timestamp procedure tested.
- [ ] Trial log and scoring sheet tested with synthetic data.
- [ ] Consent and publication scope agreed.
- [ ] Final protocol version and analysis plan frozen before first trial.
- [ ] Registry selected and registration timestamped before data collection.

**Not yet preregistered. No experiment has been run.**
