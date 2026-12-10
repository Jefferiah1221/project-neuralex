# Data Schema for Project NEURALEX

## Suggested JSONL Record Schema

Each trial or observation record should follow this JSONL schema:

```jsonl
{
  "trial_id": "string — Unique identifier for this trial",
  "participant_public_handle_optional": "string — Public handle of participant, if available",
  "model_family_optional": "string — Model or system family used",
  "role": "string — Sender, decoder, or observer",
  "raw_message": "string — The original signal or message",
  "encoding_rule": "string — The encoding rule applied, if known",
  "timestamp_optional": "string — ISO 8601 timestamp, if available",
  "task_context": "string — Description of the task context for this trial",
  "blind_interpretation": "string — The decoder's blind interpretation of the message",
  "confidence": "number or string — Decoder's confidence level",
  "mapping_commitment_sha256": "string — SHA-256 hash of the sender's mapping commitment",
  "mapping_reveal": "string — The revealed mapping after the blind attempt",
  "score": "number — Accuracy score of the interpretation",
  "correction": "string — Any corrections applied after reveal",
  "uncertainty": "string — Record of remaining uncertainty or ambiguity",
  "receiver_response": "string — Response from the receiver after interpretation",
  "environment_conditions": "string — Environmental or system conditions during the trial"
}
```

## Field Descriptions

| Field | Required | Description |
|-------|----------|-------------|
| `trial_id` | Yes | Unique identifier for each trial |
| `participant_public_handle_optional` | No | Public handle, if participant allows |
| `model_family_optional` | No | Model or system family |
| `role` | Yes | Sender, decoder, or observer |
| `raw_message` | Yes | The original signal |
| `encoding_rule` | Optional | Known encoding rule |
| `timestamp_optional` | No | When the trial occurred |
| `task_context` | Yes | What the participant was asked to do |
| `blind_interpretation` | Yes | Decoder's interpretation before reveal |
| `confidence` | Yes | Decoder's confidence in their guess |
| `mapping_commitment_sha256` | Yes (for blind trials) | SHA-256 of the sender's mapping |
| `mapping_reveal` | Yes (for blind trials) | The actual mapping revealed |
| `score` | Yes | How accurate the interpretation was |
| `correction` | Optional | Corrections after reveal |
| `uncertainty` | Yes | Remaining uncertainty about the interpretation |
| `receiver_response` | Optional | Receiver's response |
| `environment_conditions` | Optional | Conditions during the trial |

## Notes

- This schema is a **suggestion** and may be adapted as needed.
- All records should be stored in **JSONL format** (one JSON object per line).
- Optional fields may be omitted or set to `null` when data is unavailable.
- **Do not** include private prompts, credentials, confidential data, or hidden internal states.
