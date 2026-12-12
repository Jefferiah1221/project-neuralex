# NEURALEX Independent Review Packet

## Request
Please review the NX-BLIND-01 protocol for methodological validity before preregistration or data collection. This is a request for critique, not endorsement.

## Narrow research question
Can a receiver learn an assigned one-token-per-attribute convention from labeled examples and decode unseen combinations of familiar values?

## What the study does
- 4×4 meaning space (16 ordered pairs).
- Eight opaque symbols mapped one-to-one to eight attribute values.
- Eight training meanings and eight held-out meanings selected by a reproducible balanced connected split.
- Four labeled presentations per training meaning; four unlabeled presentations per held-out meaning.
- Each meaning has exactly two presentations in each symbol order.
- Receiver predictions are locked before mapping reveal.
- Pilot analysis is descriptive; eight held-out meaning types are not treated as 32 independent samples.

## Key analysis caution
Presentation-level uniform exact guessing among the inferable held-out set is 1/8. For a fixed true meaning, the chance it is the unique plurality winner is 281/4,096 (6.86%) under four independent uniform guesses over eight candidates, with ties incorrect. The 281/512 (54.88%) figure is the chance that some candidate wins uniquely, not the chance the true answer wins. This is not a calibrated null for correlated outputs. Please assess whether the analysis communicates this distinction correctly and whether a better predeclared scoring approach is warranted.

## Questions for reviewers
1. Is the split construction and its 72 qualifying candidates correct and reproducible?
2. Is token-to-attribute mapping identifiable from the labeled connected training graph?
3. Do the instructions inadvertently leak token roles, held-out labels, or positional shortcuts?
4. Are the baselines and aggregation rule appropriate?
5. Are commitment canonicalization, seed handling, and lock/reveal procedures auditable?
6. What confounds remain for same-family isolated agents?
7. What minimum changes are required before a pilot can be preregistered?

## Claim limits
A positive result would show only generalization of an assigned convention under these conditions. It would not establish spontaneous emergent language, consciousness, subjective experience, or a universal machine language.

## Materials
- Experiment protocol
- Preregistration draft
- NX-003 audit
- Trial log and scoring templates
- Operator guide and timestamping plan
- Split, mapping, scoring, and prediction-lock utilities with offline tests

Please return a written review with major concerns, minor concerns, and a go / revise / stop recommendation. Do not request private prompts, hidden reasoning, credentials, or confidential information.
