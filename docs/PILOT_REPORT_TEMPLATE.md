# NEURALEX Evaluation Design Report Template

> **Status:** Client-specific report template. Do not present this blank template as a completed audit or as evidence of a successful experiment.

## 1. Engagement summary

- Client/project identifier:
- Date:
- Scope agreed:
- Workflow and agent roles:
- Materials reviewed:
- Materials explicitly not received:

## 2. Executive findings

Summarize only supported findings. Separate:
- Direct observations from supplied material.
- Interpretations.
- Hypotheses requiring testing.

## 3. System and information-flow description

Describe the workflow at the level supported by the evidence. Identify shared prompts, memory, tools, retrieval, orchestration state, and communication channels. Mark unknowns explicitly.

## 4. Threat model and leakage review

| Potential confound | Evidence observed | Risk | Recommended control |
|---|---|---|---|
| Shared prompt/context | | | |
| Tool or retrieval leakage | | | |
| Persistent memory | | | |
| Shared orchestration state | | | |
| Timing/scheduling effects | | | |
| Human intervention | | | |

## 5. Evaluation question and hypotheses

- Narrow research question:
- Null / ordinary-explanation hypothesis:
- Alternative hypothesis:
- Observable signal:
- Receiver behavior that would count as evidence:
- What would falsify the claim:

## 6. Proposed blind evaluation

- Sender and receiver roles:
- Training phase:
- Held-out phase:
- Randomization and order balance:
- Private mapping / key custody:
- Prediction lock:
- Auditor / reveal procedure:
- Exclusion and stop rules:

Do not claim that the test has been run unless run records exist.

## 7. Baselines and scoring

- Chance baseline:
- Majority / simple heuristic baseline:
- No-training control:
- Shuffled-label control:
- Primary endpoint:
- Tie handling:
- Unit of analysis:
- Uncertainty interval / limitations:

## 8. Results

If no experiment was conducted, state: **No live experiment was conducted under this engagement.**

For each completed test, report exact input set, output set, software revision, model/provider/version if applicable, date, run ID, scoring procedure, and raw-data provenance. Never infer model internals or hidden reasoning.

## 9. Limitations and alternative explanations

List all unresolved issues, shared-prior limitations, sampling limitations, missing evidence, and reasons results may not generalize.

## 10. Recommendations

Rank actions by severity and cost. Separate no-cost corrections from work requiring additional scope, compute, API access, or client action.

## 11. Data handling and publication

- Client material retained:
- Retention/deletion date:
- Publication permission:
- Approved anonymized summary, if any:
- Confirmation that no credentials or unauthorized third-party data were received:

## 12. Final interpretation

Use conservative language. A deliberately designed synthetic convention, an ordinary instruction-following result, or a successful software test is not evidence of naturally emergent AI language. A null result is valid.
