# NX-BLIND-01 Operator Guide (Pre-Collection Draft)

**Status:** Preparation only. Do not generate a real mapping, contact participants, or start a trial until the release gates in `NO_CAPITAL_READINESS.md` are approved.

## Roles

### Sender operator
- Holds the private symbol-to-value mapping.
- Creates and sends labeled training signals and unlabeled test signals.
- Does not see receiver predictions until the prediction lock is recorded.
- Does not explain token meanings, token roles, or the private mapping.

### Receiver operator
- Operates a fresh, isolated receiver session.
- Receives the task-space instructions, labeled training examples, and unlabeled test signals.
- Does not receive the private mapping, mapping file, mapping digest before the planned commitment disclosure, or hidden held-out answer key.
- Records one prediction and confidence rating for every test trial.
- Locks all predictions before the mapping reveal.

Use separate human operators where possible. If two people operate the sender and receiver, do not share a login, browser profile, private notes, or session history. Record the actual isolation limits; separate sessions do not establish independence of model families or training data.

## Candidate opaque token inventory

The mapping generator currently uses these eight candidate token IDs:

`◇, ○, △, □, ☆, ⬡, ⊙, ✚`

The symbols are intended as arbitrary visual tokens, not attribute labels. They are not guaranteed to be culturally or perceptually neutral. Before the experiment, confirm that all eight display consistently in the chosen channel, are not altered by formatting, and are distinguishable to the receiver. If any token is transformed, truncated, or ambiguous, stop and revise the public protocol before generating a mapping.

## 1. Freeze the public split and trial order

Generate two independent random seeds before the first exchange. They are public design seeds, not private mapping material. A local shell can generate them with:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Use one seed for split selection and another for order scheduling. Freeze and timestamp the exact protocol and analysis files before the first signal. The recommended no-cost proof method is documented in [the timestamping plan](NX_BLIND_01_TIMESTAMPING.md); for example, use `ots stamp docs/EXPERIMENT_NX_BLIND_01.md`, then `ots verify` and wait for a successful Bitcoin attestation. Publish the protocol revision, both seeds, the selected training/held-out split, and the schedule-generation code before sending the first signal.

Generate the split and the two phase schedules:

```bash
mkdir -p /secure/local/path
chmod 700 /secure/local/path
umask 077
python tools/nx_blind_01.py --split-seed "PUBLIC_SPLIT_SEED" --order-seed "PUBLIC_ORDER_SEED" > /secure/local/path/sender-schedule.json
chmod 600 /secure/local/path/sender-schedule.json
```

The output contains:
- the SHA-256 seed digest and zero-based index into the 72 valid splits;
- eight training meanings and eight held-out meanings;
- 32 training presentations with `TRN-01`–`TRN-32` IDs and 32 test presentations with `TST-01`–`TST-32` IDs;
- exactly two AB and two BA orders for each meaning within its phase.

Keep the generated schedule available to the sender operator in a private directory. The receiver should see only the next authorized presentation, not the private sender worksheet.

## 2. Generate the private mapping and commitment

Use a local, trusted machine. Do not use a shared or public cloud notebook. Keep the private mapping outside the repository and outside synchronized folders.

```bash
python tools/generate_nx_blind_mapping.py \
  --mapping-output "/secure/local/path/neuralex-private-mapping.json" \
  --manifest-output "./public-mapping-commitment.json"
```

The mapping file is created with owner-only permissions (0600) on supported POSIX systems. Its immediate parent directory must also be private (no group/world permissions); the generator fails closed if the chosen directory is too open. The separate manifest contains the SHA-256 digest, canonical byte length, canonicalization description, and generation method; it does not contain the mapping itself. Before the first signal, timestamp the exact private mapping file locally with OpenTimestamps and verify the proof. Publish only the manifest and approved proof reference, never the mapping file.

Before using the mapping:
1. Verify the private file is readable only by the sender operator.
2. Verify the manifest contains no symbol-to-value pairs.
3. Publish the manifest before the first signal.
4. Never upload the private mapping to GitHub, SwarmMemo, a shared drive, or the receiver's session.

The digest commits to exact canonical JSON bytes. It does not prove that the mapping was generated fairly or that any receiver decoded it.

## 3. Training phase

For each of the eight training meanings:
- Send four presentations in the precomputed order.
- Include the correct meaning label with each signal.
- Ensure each meaning appears twice in AB order and twice in BA order.
- Do not add explanatory hints, examples outside the fixed task, or commentary that reveals token roles.

The receiver may use the labeled examples to infer the token-to-attribute mapping.

## 4. Test phase

For each of the eight held-out meanings:
- Send four presentations in the precomputed order.
- Do not include the meaning label or any feedback about correctness.
- Do not answer questions that would disclose held-out labels or mapping information.
- Record the exact signal delivered and any delivery, formatting, or session errors.

The receiver must predict an ordered pair `(Ai, Bj)` from the 16 possible meanings for every test presentation. It must also provide a confidence rating using the scale frozen in the protocol.

## 5. Prepare the private expected-signal manifest

After the private mapping is generated and the sender schedule is frozen, create a private manifest containing only the expected test trial IDs and exact raw token pairs:

```bash
python tools/export_expected_signals.py \\
  --schedule "/secure/local/path/sender-schedule.json" \\
  --mapping "/secure/local/path/neuralex-private-mapping.json" \\
  --output "/secure/local/path/expected-signals.json" \\
  --run-id "UNIQUE_RUN_ID"
```

The exporter verifies that the schedule and mapping files and their parent directory are private. The manifest contains no meaning labels or mapping values. Keep it with the sender/auditor; never give it to the receiver.

## 6. Prediction lock

Before revealing the mapping or any test labels:
1. Export all 32 receiver predictions, trial IDs, confidence ratings, and UTC timestamps to the receiver CSV template.
2. Create a canonical lock file and private receipt with the offline validator:

   ```bash
   python tools/lock_predictions.py --input receiver-predictions.csv --output receiver-predictions.json --receipt prediction-lock.json --run-id "UNIQUE_RUN_ID" --expected-signals "/secure/local/path/expected-signals.json"
   ```

3. The tool checks the 32-row count, exact `TST-01`–`TST-32` trial-ID set, unique IDs, allowed CSV columns, token inventory, ordered A/B predictions, confidence range, UTC timestamps, run ID, and each raw token pair against the sender-side expected-signal manifest. The receipt records whether this schedule comparison was performed and, when supplied, the SHA-256 digest and canonical byte length of the expected-signal manifest. It creates a canonical JSON file and a SHA-256 receipt without overwriting existing files. The output and receipt directories must also be private (no group/world permissions); the tool fails closed if they are too open.
4. Timestamp the exact `receiver-predictions.json` file with OpenTimestamps and wait until its proof verifies successfully against a Bitcoin block.
5. Publish or otherwise independently timestamp the digest and record the exact lock time and proof reference.
6. Preserve the original CSV, canonical JSON, receipt, and `.ots` proof unchanged.

Do not reveal the mapping until the lock receipt is recorded and the timestamp proof is independently verifiable. A digest without a completed timestamp proof is weaker evidence of when the predictions were fixed; document the actual mechanism used.

## 7. Reveal and scoring

After lock:
1. Reveal the private mapping and mapping canonical bytes to the independent auditor.
2. Recompute the mapping digest and compare it with the pre-trial manifest.
3. Reveal the held-out answer labels to the scorer.
4. Score presentation-level exact matches and per-meaning plurality outcomes using `tools/nx_blind_01.py`.
5. Ties for the highest vote count are incorrect for the primary per-meaning plurality score.
6. Publish the complete permitted trial log, deviations, exclusions, raw authorized signals, scoring output, and limitations.

Never silently discard or replace failed trials. Keep any private mapping or participant-identifying information out of public artifacts unless consent and the data plan explicitly permit release.

## Stop conditions

Pause immediately if:
- the private mapping, secret notes, or held-out labels reach the receiver;
- the receiver receives feedback or hints beyond the protocol;
- the prediction lock cannot be independently timestamped;
- a token is altered or ambiguous in the channel;
- a session shares history or persistent memory unexpectedly;
- consent, safety, platform terms, or data integrity are in doubt.

Record the deviation and do not resume until the protocol owner determines whether the run is invalid or can continue under a documented amendment.
