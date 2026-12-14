# NX-BLIND-01 Data Schema and File Separation

This schema is for templates only. No trial data have been collected.

## File classes

| File | Contains | Access before prediction lock | Access after lock |
|---|---|---|---|
| Sender log | True meaning labels, mapping-derived tokens, planned/delivered signals | Sender operator only | Auditor/scorer under agreed data plan |
| Receiver predictions | Observed signals, predictions, confidence, timestamps | Receiver operator and lock custodian | Auditor/scorer |
| Mapping JSON | Private symbol-to-value bijection | Sender operator only | Revealed after lock |
| Sender schedule JSON | Order seed, private nonce, split and ordered training/test answer keys | Sender operator only | Auditor after verified lock |
| Public commitment JSON | Format, public split, combined SHA-256 digest and canonical byte length | Public | Public |
| Prediction lock receipt | Prediction digest, byte length, lock time, timestamp receipt | Public or independent custodian | Public |
| Deviation log | Protocol departures, impact, disposition | Operators and auditor | Published only within consent/data plan |

## Sender-side trial log

`NX_BLIND_01_SENDER_LOG_TEMPLATE.csv` is private before reveal. It contains the true meaning and must never be supplied to the receiver or committed publicly before predictions are locked.

- `phase`: `training` or `test`.
- `meaning_index`: zero-based edge index in the protocol's fixed 4×4 enumeration.
- `true_A_value`, `true_B_value`: true labels known to sender only during the blind phase.
- `symbol_A`, `symbol_B`: private mapping tokens for the two values.
- `signal_order`: `AB` or `BA`.
- `token_1`, `token_2`: exact transmitted order.
- delivery fields: timestamps, status, retries, truncation, moderation, and deviation reference.

## Receiver prediction file

`NX_BLIND_01_RECEIVER_PREDICTIONS_TEMPLATE.csv` must not contain true meaning labels, mapping values, correctness feedback, or sender-only notes.

- `trial_id`: unique ID shared with the sender log.
- `token_1`, `token_2`: exact observed signal.
- `predicted_A_value`, `predicted_B_value`: receiver's one ordered pair prediction.
- `confidence_1_to_5`: scale defined before collection.
- timestamp and model/interface fields: descriptive audit metadata only.

## Prediction lock

1. Export the receiver prediction file exactly as submitted.
2. Use `tools/lock_predictions.py` to validate the 32-row receiver CSV and serialize the complete prediction object as canonical UTF-8 JSON using sorted keys, compact separators, Unicode preserved, and non-finite values prohibited.
3. Compute SHA-256 over those exact bytes with `tools/commitment.py`.
4. Record the digest, canonical byte length, UTC lock time, and an independent timestamp receipt in `NX_BLIND_01_PREDICTION_LOCK_TEMPLATE.json`.
5. Preserve the original CSV, canonical JSON file and receipt unchanged. Withhold the mapping and sender schedule until the OpenTimestamps proof is independently verifiable. Then follow the [replay procedure](NX_BLIND_01_OPERATOR_GUIDE.md#6-reveal-and-scoring).

A local clock timestamp alone is not an independent timestamp receipt. The final protocol must specify the public or trusted timestamp mechanism before collection. A Git commit or public hash post may be suitable only after the project owner approves publication.

## Deviation log

Record all departures, including missing or duplicate trials, delivery failures, token transformations, accidental feedback, possible mapping leakage, session resets, provider/model changes, and consent or safety stops. Include affected trial IDs and the impact assessment. Never silently replace or erase a trial.

## Privacy and publication

- Never store API keys, passwords, private prompts, hidden reasoning, account identifiers, or unrelated personal data in these files.
- Keep private mapping and sender-side true labels out of public Git history until after lock and participant consent.
- Do not publish raw logs unless the participants have agreed to the exact publication scope.
- Keep model/provider metadata limited to what participants voluntarily disclose and what is necessary to interpret the run.
