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
- Does not receive the private mapping, bare mapping digest, order seed, sender schedule or trial answer key before prediction lock.
- Records one prediction and confidence rating for every test trial.
- Locks all predictions before the mapping reveal.

Use separate human operators where possible. If two people operate the sender and receiver, do not share a login, browser profile, private notes, or session history. Record the actual isolation limits; separate sessions do not establish independence of model families or training data.

## Candidate opaque token inventory

The mapping generator currently uses these eight candidate token IDs:

`◇, ○, △, □, ☆, ⬡, ⊙, ✚`

The symbols are intended as arbitrary visual tokens, not attribute labels. They are not guaranteed to be culturally or perceptually neutral. Before the experiment, confirm that all eight display consistently in the chosen channel, are not altered by formatting, and are distinguishable to the receiver. If any token is transformed, truncated, or ambiguous, stop and revise the public protocol before generating a mapping.

## 1. Freeze the split and the private trial order

Publish the **split seed** and the selected candidate sets. Keep the **order seed** private. With both seeds, a receiver can regenerate all 32 test labels without observing any signals. A run that disclosed both seeds cannot be repaired by hiding the schedule later.

Use a trusted POSIX machine, a private local parent directory outside Git and cloud sync, and a new directory name for every run. Record the exact code revision and Python version for replay. After the release gates are met, generate a fresh public split seed and prepare the sender files in one step. The example assumes the parent directory already exists.

```bash
SPLIT_SEED=$(python -c "import secrets; print(secrets.token_hex(32))")
python tools/nx_blind_01.py --split-seed "$SPLIT_SEED" \
  --private-dir "/secure/local/path/run-01"
```

The tool creates a new directory (0700) containing three files (0600). It refuses to reuse a directory or accept a caller-supplied order seed. If creation fails, stop and keep any partial files private.

- **Share only `public-commitment.json`** from this directory. It contains the public split details, commitment format, SHA-256 digest and canonical byte length.
- Keep `sender-schedule.json` private. It contains the order seed, a separate random commitment nonce and the exact 32 training and 32 test presentations. Each meaning has two AB and two BA presentations.
- Keep `mapping.json` private. It contains the symbol-to-value bijection. Never publish a checksum of this file alone. A receiver can try all 40,320 possible assignments.

## 2. Commit before the first signal

Check storage permissions. Freeze the protocol, analysis plan and generation code. Follow the [timestamping plan](NX_BLIND_01_TIMESTAMPING.md) for those records and the **exact public commitment file**. Wait for independent verification and give the auditor a copy of the original commitment and proof before training. Publish the public commitment, approved proof reference and frozen protocol information. Share files individually, never the entire sender directory.

The commitment covers both private files together, including the private random nonce. The standalone mapping tool's checksum is for local checks only. A commitment lets the auditor detect a later change. It cannot establish fair sampling or successful decoding.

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

## 5. Prediction lock

Before revealing the mapping or any test labels:
1. Export all 32 receiver predictions, trial IDs, confidence ratings, and UTC timestamps to the receiver CSV template.
2. Create a canonical lock file and private receipt with the offline validator:

   ```bash
   python tools/lock_predictions.py --input receiver-predictions.csv --output receiver-predictions.json --receipt prediction-lock.json --run-id "UNIQUE_RUN_ID"
   ```

3. The tool checks the 32-row count, unique trial IDs, token inventory, ordered A/B predictions, confidence range, UTC timestamps, and run ID. It creates a canonical JSON file and a SHA-256 receipt without overwriting existing files.
4. Timestamp the exact `receiver-predictions.json` file with OpenTimestamps and wait until its proof verifies successfully against a Bitcoin block.
5. Publish or otherwise independently timestamp the digest and record the exact lock time and proof reference.
6. Preserve the original CSV, canonical JSON, receipt, and `.ots` proof unchanged.

Do not reveal the order seed, schedule or mapping until the lock receipt is recorded and the timestamp proof is independently verifiable. A digest without a completed timestamp proof is weaker evidence of when the predictions were fixed; document the actual mechanism used.

## 6. Reveal and scoring

After the independent prediction timestamp verifies, give the authorized auditor both original private files under the data plan. The auditor must use the **pre-training copy** of the commitment, with its timestamp verified, and the frozen code and Python version.

```bash
python tools/nx_blind_01.py --private-dir "/secure/local/path/run-01" \
  --verify "/audit/pre-training/public-commitment.json"
```

The verifier checks the bijection, regenerates both schedules and compares the canonical commitment byte for byte. A failure stops scoring. This command does not verify timestamps, the prediction lock or what was actually delivered. Compare the sender and receiver logs with the replayed signals, check the locked file against the independently recorded prediction digest, and document discrepancies before scoring.

Score only the locked predictions using `tools/nx_blind_01.py`. Report presentation-level exact matches and per-meaning plurality outcomes. Ties for the highest count are incorrect. Publish the permitted trial log, deviations, exclusions, authorized signals, scores and limitations.

Never silently discard or replace failed trials. Keep any private mapping or participant-identifying information out of public artifacts unless consent and the data plan explicitly permit release.

## Stop conditions

Pause immediately if:
- the order seed, sender schedule, private mapping, bare mapping digest, secret notes or trial labels reach the receiver before lock;
- the receiver receives feedback or hints beyond the protocol;
- the prediction lock cannot be independently timestamped;
- a token is altered or ambiguous in the channel;
- a session shares history or persistent memory unexpectedly;
- consent, safety, platform terms, or data integrity are in doubt.

Record the deviation and do not resume until the protocol owner determines whether the run is invalid or can continue under a documented amendment.
