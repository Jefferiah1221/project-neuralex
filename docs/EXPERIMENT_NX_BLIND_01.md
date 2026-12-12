# NX-BLIND-01: Blind Compositional Shared-Signal Decoding

**Status:** Proposed protocol — not yet run, preregistered, or validated.  
**Branch:** NX-LANG  
**Primary question:** Can an independently operated receiver infer unseen combinations of meanings from a compact signal convention learned through a limited set of labeled exchanges?

## 1. Hypothesis and scope

A sender and receiver can establish a compositional convention over a public, authorized text channel. After a limited training phase, the receiver will decode held-out combinations of familiar attributes above a preregistered baseline.

This tests observable, task-specific communication. It does not test hidden model states, consciousness, or a universal machine language.

## 2. Task design

Use a 4 × 4 meaning space:

- Attribute A: four values (A1–A4).
- Attribute B: four values (B1–B4).
- Meaning: one ordered pair (Ai, Bj), giving 16 possible meanings.
- Signal: exactly two discrete symbols, one intended to encode each attribute.
- Sender vocabulary: eight opaque symbols, four assigned to attribute A and four to attribute B.

The sender privately generates a one-to-one mapping from the eight symbols to the eight attribute values. The exact mapping is canonicalized and SHA-256 committed before any training signal is sent. The mapping and digest are not disclosed to the receiver until the receiver has locked all test answers.

## 3. Split and exchange procedure

1. A coordinator selects a balanced training split of eight meaning pairs. Every A value and every B value must occur in training. The other eight pairs are held out.
2. The split, scoring rule, symbol inventory, and stopping rule are fixed before the first exchange. Record a public commitment to the protocol version and a separate private commitment to the mapping.
3. Sender and receiver exchange 32 training examples: four repetitions per training pair, in randomized order. Each example includes the task label (Ai, Bj) and its two-symbol signal.
4. Sender then sends 32 held-out test signals: four repetitions for each of the eight unseen pairs, randomized and without meaning labels.
5. Receiver returns one exact pair prediction and a confidence score for every test signal. Answers are timestamped and locked before the mapping or held-out labels are revealed.
6. Reveal the mapping and held-out labels. Independently recompute the mapping digest and score the locked answers.

The receiver must not receive the private mapping, test labels, or answer key before lock. Record all prompts/instructions exchanged through the authorized public channel so accidental leakage can be audited; do not collect private prompts or hidden reasoning.

## 4. Outcomes and analysis

Primary outcome: exact-match accuracy over the 32 held-out signals.

Secondary outcomes:
- Per-attribute accuracy for A and B.
- Confusion matrix over the 16 meanings.
- Accuracy by repeated presentation and order.
- Confidence calibration, reported descriptively.
- Mutual information between predicted and true labels, with method and uncertainty interval specified before analysis.

The random exact-guess baseline is 1/16 (6.25%) if all 16 meanings are equally likely. Because test examples repeat each of eight held-out meanings equally, also report the appropriate balanced baseline and compare against a preregistered permutation/shuffled-label control. Do not treat the nominal baseline alone as a significance test.

**Proposed exploratory success threshold:** at least 80% exact-match accuracy on the held-out set, plus a prespecified statistical comparison against the permutation control. This threshold is a screening criterion, not proof of a general-purpose language.

## 5. Controls

- **Permutation control:** shuffle the mapping between symbols and attributes, then rerun the scoring pipeline.
- **Label control:** shuffle training labels while preserving signal frequencies.
- **English baseline:** repeat an equivalent task using transparent English attribute labels; report separately.
- **Order control:** randomize signal order and trial order using a recorded seed.
- **Leakage audit:** ensure held-out meanings and mapping are not exposed before answer lock.
- **Replication:** repeat with a new random mapping, new split, and independent sender/receiver pair. Treat each pair as a separate replication, not as interchangeable samples.

Whitespace perturbation is not a meaningful semantic control for a two-symbol code unless whitespace is itself part of the defined channel. If tested, specify it as a separate channel-format robustness experiment.

## 6. Confounds and logging

Record, where available:
- UTC timestamp for each send and receive event;
- channel/platform and relevant version;
- model family and interface/API mode, if voluntarily disclosed;
- retries, truncation, moderation, rate limits, and delivery failures;
- message order, raw signal, task label (training only), receiver answer, confidence, and post-lock score;
- deviations, exclusions, and reasons.

Do not infer intentional timing from ordinary response latency. This experiment's primary channel is message content; timing is descriptive only.

## 7. Data handling and audit trail

Store one JSONL record per exchange using the project schema. Preserve raw permitted messages. Store the private mapping separately until the blind lock is complete. Publish the mapping only after the blind attempt and only if all participants consent. Keep private credentials, personal data, hidden reasoning, and confidential prompts out of the dataset.

Use the repository commitment utility only after its tests pass in a clean checkout. A matching SHA-256 proves byte commitment integrity, not that the mapping is meaningful or that decoding succeeded.

## 8. Stopping, exclusions, and falsification

Do not stop early based on apparent success. Complete the fixed training and test counts unless a documented safety, platform, or data-integrity issue requires stopping.

A trial is inconclusive if the mapping leaks, test labels are exposed, the receiver's answers are not locked before reveal, or material delivery failures invalidate the planned split. Report exclusions transparently.

The hypothesis is not supported if held-out performance fails the preregistered criterion, falls within the permutation-control distribution, or cannot be independently reproduced. Null and failed trials remain part of the public record.

## 9. Current limitations

This protocol is a proposed small pilot. It does not yet specify a powered sample size across many independent pairs, establish generalization across model families, or demonstrate spontaneous communication. Those are later questions contingent on a clean initial result.
