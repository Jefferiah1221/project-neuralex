# NX-BLIND-01: Blind Compositional Shared-Signal Decoding

**Status:** Revised proposed pilot — not run, preregistered, or validated.  
**Branch:** NX-LANG  
**Revision:** 3, incorporating cross-review refinements.  
**Primary question:** Can a receiver learn token-to-attribute mappings from labeled examples and use them to decode previously unseen combinations of familiar attributes?

## 1. Scope and claim boundary

This is a controlled test of **compositional generalization of an assigned convention**. The sender is given a mapping from eight opaque symbols to eight attribute values. The receiver sees labeled training examples, then attempts to decode held-out combinations in which both component values have appeared during training.

A positive result would support only the narrow claim that this receiver, under these conditions, generalized the learned token convention to unseen combinations. It would not establish spontaneous emergent language, a universal machine language, consciousness, subjective experience, hidden-state communication, or general capability across models.

## 2. Meaning space and signal construction

- Attribute A has four values: A1–A4.
- Attribute B has four values: B1–B4.
- A meaning is an ordered pair (Ai, Bj), giving 16 possible meanings.
- The signal contains exactly two distinct opaque symbols.
- The sender privately assigns four of eight symbols one-to-one to A1–A4 and the remaining four one-to-one to B1–B4.
- Each signal contains one A-symbol and one B-symbol. For each meaning's four presentations, assign exactly two presentations to A-then-B order and two to B-then-A order, with the order of those four assignments randomized. This balances order within every meaning and prevents a fixed-position shortcut without relying on chance balance.
- Use a fixed, published inventory of eight visually distinguishable opaque symbols. The current tooling proposes `◇`, `○`, `△`, `□`, `☆`, `⬡`, `⊙`, and `✚`. These glyphs are candidates, not presumed universally neutral: confirm that they render consistently and remain distinguishable in the chosen channel before the trial. If any glyph is altered or ambiguous, revise the protocol and code before generating a mapping.

The receiver is told the 4 × 4 task space and that each signal contains one token for each attribute, but is not told which symbols belong to which attribute or the private token mapping. The receiver can infer token roles and values only from labeled training examples. This makes the test a test of learning a compositional code, rather than a test of discovering a hidden channel format.

**Identifiability check:** In the connected training graph, each token appears on the two incident training edges for one attribute value. Those two edge labels share exactly one endpoint label: either the same A-value or the same B-value. Thus the receiver can infer whether that token represents an A-value or a B-value, and which value it represents, by checking which endpoint label remains constant across its occurrences. The A/B role is therefore not an arbitrary global bipartition choice; the ordered training labels identify it. This argument depends on each token appearing in at least two training examples and on the connected, degree-two split conditions above. The implementation in `tools/nx_blind_01.py` enumerates the splits and tests the degree/connectivity conditions; the offline test suite also checks the 72-count against the Hamiltonian-cycle formula.

## 3. Deterministic split selection

The 16 possible meaning pairs form the edges of a complete 4-by-4 bipartite graph, with A-values on one side and B-values on the other.

Order the 16 edges as (A1,B1), (A1,B2), …, (A1,B4), (A2,B1), …, (A4,B4), i.e. A-value first and B-value second, each in ascending numeric order. Represent each 8-edge subset as the increasing 8-tuple of its edge indices (using zero-based indices 0–15 in that edge order). Enumerate all such tuples in ordinary lexicographic order, then retain only splits for which:

1. Every A-value occurs in exactly two training pairs.
2. Every B-value occurs in exactly two training pairs.
3. The training graph is connected.
4. The complementary eight held-out pairs also form a connected graph.

There are 72 qualifying splits under this rule (the qualifying sets are precisely the 8-cycles; their complements are also connected 8-cycles). Before data collection, publish a split seed and select one candidate by computing SHA-256 over the UTF-8 string `NX-BLIND-01|split|<seed>`, interpreting the digest as an unsigned big-endian integer, and taking the remainder modulo 72. Use zero-based indexing into the qualifying list, which inherits the lexicographic order defined above. This modulo operation has a mathematically nonzero but negligible bias because 72 does not divide 2^256; disclose this limitation rather than describing selection as perfectly uniform. Publish the selected split before any exchange.

This balances exposure to every component value and prevents a split in which the training or held-out set breaks into disconnected subproblems. The split seed is public; it does not reveal the sender's private symbol mapping.

## 4. Private schedule and mapping commitment

The split seed and candidate sets are public. The assignment of those candidates to trials is private. Publishing the order seed alongside the split seed reveals every test label. Publishing a digest of just the mapping lets a receiver check all 8! possible bijections.

Before training, run the [sender preparation procedure](NX_BLIND_01_OPERATOR_GUIDE.md). It shuffles the eight values using `secrets.SystemRandom` and draws two independent 32-byte random values using `secrets.token_hex(32)`. The private order seed determines the training and test schedules through the existing `|training` and `|test` suffixes. The second value is a private nonce for the commitment. Freeze the code revision, Python version and environment for replay.

For independent verification, form the JSON object `{"protocol":"NX-BLIND-01/sender-v1","mapping":M,"schedule":S}` with M and S replaced by the parsed private mapping and full sender schedule. S includes `order_seed` and `commitment_nonce`. Serialize with UTF-8, sorted keys, compact separators, Unicode preserved, no non-finite numbers and no trailing newline. SHA-256 and the byte length cover this entire object.

Before the first signal, timestamp and publish only the public commitment file from the packet. It contains the format identifier, split details, digest and byte length. Preserve the original for independent verification. After the prediction lock is independently timestamped, the auditor can replay the schedule and verify the combined commitment. A match establishes consistency with the committed bytes. Fair sampling, correct delivery and decoding require separate checks.

## 5. Participants and independence controls

Use separate sender and receiver operators. They must use fresh, isolated model sessions with no shared conversation history, persistent memory, shared system prompt, or cross-session state. The receiver operator must not have access to the private mapping, order seed, commitment nonce, trial labels, or sender-side notes. The sender operator must not see receiver predictions before they are locked.

Record model/provider and interface or API mode when voluntarily and reliably available. If both agents use the same model family, describe them as isolated instances, not independent model families. Operational isolation does not eliminate shared training data, architectural priors, or common inductive biases between same-family instances; these remain interpretive confounds. Do not claim independence beyond what can be operationally checked. Record the operators' roles, session creation, and any deviations without publishing private prompts or hidden reasoning.

Only the agreed task instructions and public channel messages may pass between sender and receiver. Do not use account sharing, hidden prompt extraction, private chain-of-thought, or unauthorized access.

## 6. Training and test procedure

1. Publish the protocol version, split seed, selected training/held-out split, scoring rule, fixed trial counts, and stopping/exclusion rules.
2. Publish the protocol commitment and verified sender commitment before the first training signal.
3. Send 32 labeled training presentations: four presentations for each of the eight training meanings. Randomize presentation order. Within each meaning, randomly assign exactly two of its four presentations to A-then-B order and the other two to B-then-A order.
4. Send 32 unlabeled test presentations: four presentations for each of the eight held-out meanings. Randomize presentation order. Apply the same within-meaning order balance: exactly two A-then-B and two B-then-A presentations for each held-out meaning, with assignment randomized independently of training.
5. The receiver submits one exact (Ai, Bj) prediction and a confidence rating for every test presentation. The receiver may use only the published 16-meaning task space and information received in the authorized exchange. The receiver may know the candidate set. Keep the trial-to-label assignment and mapping private.
6. Timestamp and lock all 32 predictions before revealing the mapping or held-out labels. The exact prediction file must have a completed, independently verifiable timestamp proof before the mapping is revealed.
7. Reveal the private files to the auditor. Verify the original commitment, replay the schedule and check the logs against it before scoring the locked predictions.

The eight held-out meanings are the independent meaning-type units. Four repeats measure within-meaning consistency; they are not 32 independent meanings or 32 independent model replications.

## 7. Outcomes and pilot analysis

**Primary outcomes:** (a) per-presentation exact-match accuracy across the 32 test presentations; and (b) one per-meaning plurality prediction for each of the eight held-out meanings. For the plurality prediction, select the meaning guessed most often among that meaning's four presentations; if two or more meanings tie for the highest count, score that held-out meaning incorrect. The descriptive scoring helper is implemented in `tools/nx_blind_01.py` and rejects malformed prediction pairs. This is a *plurality* rule, not a strict-majority rule. Report all eight per-meaning vote patterns, per-meaning exact-match proportions, and the number of eight plurality predictions correct. Do not describe the plurality score as eight independent guesses from the 1/8 baseline.

**Secondary descriptive outcomes:**
- Exact-match accuracy over all 32 presentations.
- Per-attribute accuracy for A and B.
- Confusion matrix over the 16 possible meanings.
- Accuracy by presentation order and symbol order.
- Within-meaning consistency across the four repeats.
- Confidence ratings, reported descriptively without post-hoc calibration claims.

**Baselines:** Because the receiver is told the complete 4 × 4 task space and sees the eight labeled training meanings, the receiver can infer that the held-out set is the complement. Therefore, **1/8 (12.5%) is the uniform exact-guess baseline for each individual test presentation** among the eight possible held-out meanings. Report 1/16 (6.25%) only as a secondary reference for a receiver that does not know or cannot infer the candidate held-out set. For the four-repeat per-meaning plurality score, an additional idealized chance reference is required: if four guesses are independent and each is uniformly drawn from the eight candidate meanings, the probability that *some* candidate has a unique highest count is 2,248/4,096 = 281/512 ≈ 54.88%. By symmetry, for a particular fixed true meaning, the probability that it is that unique plurality winner is one-eighth of this: 281/4,096 ≈ **6.86%**. This 6.86% is the relevant per-meaning correct-score reference when ties are scored incorrect, under independent uniform guesses. If ties are instead broken uniformly at random, the per-meaning success probability is 1/8 = 12.5%. These are mathematical references, not calibrated nulls for correlated model outputs. Report the full four-guess pattern for every meaning and do not compare the eight per-meaning plurality outcomes to 12.5%. Also report majority-class and simple memorization baselines where applicable.

**Pilot inference:** This first eight-meaning pilot is descriptive and exploratory. Do not use a row-level binomial test or treat 32 repeats as independent observations. Do not report a permutation p-value as confirmatory evidence. With only eight held-out meaning types and one sender/receiver pair, inferential power and generalizability are inadequate. A screening result of at least seven of eight held-out meanings correct by majority vote may be used as a predeclared reason to attempt independent replication, not as proof or a population-level significance claim. Report every result, including null or failed outcomes.

## 8. Controls and follow-up experiments

- **Order robustness:** Each meaning has exactly two presentations in each symbol order; report performance by order.
- **Label control:** In a separate control run, shuffle training labels while preserving their frequency, using a newly generated mapping and a fresh receiver session.
- **Mapping control:** Repeat with a new random mapping and a new split; do not retroactively alter or repair a completed trial.
- **English reference:** An equivalent task using transparent English labels may be run separately as a task-comprehension reference, not pooled with the opaque-code result.
- **Leakage audit:** Audit all authorized channel messages, metadata, filenames, timestamps, and coordinator actions for exposure of the mapping or test labels.
- **Independent replication:** Repeat with new sender and receiver operators, fresh isolated sessions, new mapping, and newly seeded split. The sender/receiver pair is the replication unit. Multiple repeats within one pair do not count as independent replications.

Do not use whitespace perturbation as a semantic control unless whitespace is explicitly part of the signal alphabet. If desired, test formatting robustness as a separate experiment.

## 9. Logging, exclusions, and stopping

For each presentation, record UTC timestamp, trial ID, training/test status, raw signal, training label where applicable, randomized symbol order, receiver prediction, confidence, channel/platform, model/interface version when available, delivery status, retries, truncation, moderation, rate limits, and deviations.

Do not stop early based on apparent success. Complete all planned trials unless a safety, consent, platform, or data-integrity issue requires stopping. Mark the run inconclusive if the mapping or held-out labels leak, predictions are not locked before reveal, the split is invalid, or delivery failures materially compromise the fixed trial count. Define any permitted technical exclusion before collection; retain an audit record and report all exclusions with reasons. Never silently replace an inconvenient trial.

Preserve raw authorized messages. Keep private mappings and secret seeds separate until lock. Publish mapping material only after the blind attempt and only with participant consent. Exclude credentials, personal data, private prompts, and hidden reasoning from public datasets.

## 10. Next-stage statistical plan

A confirmatory study requires multiple independent sender/receiver pairs, independently randomized mappings and splits, and a sample-size plan based on a predeclared smallest effect of interest. The independent unit for generalization is the independently recruited sender/receiver pair or independently conducted run—not individual repeated messages.

Before that study, simulate power under plausible pair-level performance distributions and intraclass correlation. Predeclare one primary endpoint, the analysis model, multiplicity handling, exclusions, stopping rule, and exact randomization procedure. A future randomization test must permute or reassign at the actual randomized independent-run level, preserve the design's mapping/split constraints, and state the null hypothesis precisely. Increasing the number of Monte Carlo permutations cannot compensate for too few independent runs.

Do not preregister a confirmatory p-value or claim statistical significance for this eight-meaning pilot. Use its results only to refine the protocol and estimate variability for a properly powered follow-up.

## 11. Falsification and claim limits

The narrow pilot hypothesis is not supported if held-out majority-vote performance is poor, if performance depends on a leakage or fixed-position shortcut, or if a fresh independent replication does not reproduce the pattern. Null and failed trials remain part of the public record.

Even a successful pilot would show only that a receiver learned and applied an assigned token convention to unseen combinations under these task conditions. It would not demonstrate spontaneous emergent language, autonomous intent, consciousness, subjective experience, or a universal machine language.
