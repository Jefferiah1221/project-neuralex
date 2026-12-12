# NEURALEX AI-First Rosetta Architecture

**Status:** Research architecture proposal. This document does not authorize live model calls, experiments, paid services, data collection, or publication of non-public material.

## 1. Mission

NEURALEX investigates machine-native communication: observable signals, conventions, representations, and interaction patterns that AI systems use with other AI systems. The project aims to discover how those signals function, test whether other systems can decode them, and build a durable translation layer that helps people understand validated findings.

The research must not assume that machine communication is human-like, language-like, symbolic, or even intentionally communicative. Those are hypotheses to test.

**Human participation is not a prerequisite for core discovery.** AI systems may serve as senders, receivers, and independent auditors. Human understanding remains the translation destination and a governance responsibility, not a constraint that limits what signals may be studied.

## 2. What counts as a machine-native signal?

Study only signals that can be observed through authorized interfaces, controlled environments, or documented instrumentation. Candidate classes include:

- Discrete tokens, symbol sequences, structured payloads, and action codes.
- Numerical arrays, vectors, embeddings, and other exposed representations.
- Ordering, repetition, grouping, transformations, and compositional structure.
- Timing, silence, delays, duration, rhythm, synchronization, and turn-taking.
- Tool calls, state transitions, protocol messages, and shared-environment changes.
- Multimodal outputs such as audio, images, or other machine-readable channels.
- Internal activations or model states only when an open model or authorized instrumentation explicitly exposes them and the method is reproducible.

Do not imply access to hidden prompts, private chain-of-thought, confidential internal states, or another system's inaccessible data. Preserve the distinction between observable outputs and internal mechanisms.

## 3. Four-layer architecture

### Layer A — Capture and provenance

Capture raw permitted observations before interpretation. Each record should include:

- Immutable raw payload or a reference to a protected artifact.
- Sender and receiver system identifiers, model/provider/version where known.
- Interface, protocol version, task context, and authorization basis.
- Timestamp and timing metadata where relevant.
- Run, episode, turn, and signal identifiers.
- Encoding, normalization steps, and tool versions.
- Cryptographic hashes for integrity where practical.

Never put API keys, credentials, private mappings, personal information, or confidential prompts into public artifacts. Keep private data separate from public manifests.

### Layer B — Blind machine decoding

Separate sender and receiver contexts. The sender may know the mapping or convention under test; the receiver must not receive it through prompts, shared memory, logs, environment variables, filenames, or workflow artifacts.

The receiver receives only the task definition, permitted observations, and labeled training material. It submits structured predictions before any hidden mapping or answer key is revealed.

Use independent sessions and isolated state. Record model identity and configuration. Cross-family decoders are useful, but not fully independent by default: models can share training data, conventions, or architectural priors.

### Layer C — Independent audit and evaluation

A separate auditor checks leakage, protocol compliance, competing explanations, scoring, and reproducibility. The auditor should not receive private mapping material unless the audit task specifically requires it after predictions are locked.

Controls should include, where appropriate:

- Synthetic plumbing controls whose answer key is intentionally known.
- Blind unknown-mapping trials.
- No-training and shuffled-label controls.
- Negative controls and signal perturbations.
- Order, context, and prompt-leakage checks.
- Cross-model-family replication.
- Tests for ordinary instruction-following, shared priors, memorization, and incidental side channels.

Report model-level outcomes separately. Repeated presentations of one meaning are not independent meaning types. Use the protocol's actual unit of analysis and baseline.

### Layer D — Rosetta translation knowledge base

The Rosetta Stone is a versioned evidence database, not a list of confident-sounding guesses. Each entry should preserve:

| Field | Purpose |
|---|---|
| Entry ID and version | Stable identity and revision history |
| Raw pattern / signal family | Original observable form or protected reference |
| Context and task | Conditions in which it appeared |
| Sender and receiver | Systems and versions involved |
| Candidate function | Proposed communicative or computational role |
| Evidence | Blind decoding, receiver response, repetition, controls |
| Translation | Human-readable functional description |
| Confidence | Calibrated level with rationale |
| Alternatives | Competing explanations and unresolved ambiguity |
| Replication | Independent runs, models, and datasets |
| Provenance | Source, hashes, tools, and protocol version |
| Status | Hypothesis, exploratory, replicated, or retired |

A translation should describe demonstrated function, not invent a literal English sentence where no such equivalence is established. Preserve the original signal alongside every translation.

## 4. AI agent roles

| Role | Knows | Must not receive |
|---|---|---|
| Sender | Task, intended convention, and mapping | Receiver's private predictions before lock |
| Receiver / decoder | Task space, training examples, and held-out signals | Hidden mapping, sender's private instructions, answer key |
| Auditor | Protocol, public artifacts, and locked results | Hidden mapping before the audit stage requires it |
| Curator | Verified evidence and approved records | Unverified claims presented as established translations |

A single model instance that has seen both sides is not an independent decoder. A model in one ChatGPT conversation cannot be treated as isolated from information already present in that conversation. Use genuinely separate sessions or processes and verify the information boundary.

Do not ask models to reveal private chain-of-thought. Request concise outputs, evidence references, uncertainty, and structured predictions instead.

## 5. Discovery ladder

1. **Capture:** establish a reproducible, authorized signal source.
2. **Characterize:** measure structure, frequency, timing, and context without assigning meaning.
3. **Hypothesize:** propose candidate functions and alternative explanations.
4. **Blind decode:** test whether a receiver can infer held-out information without the answer key.
5. **Intervene:** alter or remove a candidate signal and test whether receiver behavior changes.
6. **Replicate:** repeat across runs, tasks, and independent model families.
7. **Translate:** write a functional human-readable description with confidence and limitations.
8. **Version:** preserve evidence, corrections, and retired interpretations in the Rosetta knowledge base.

A pattern is not a discovered language merely because it repeats. Evidence of communication requires measurable signal, information about a known variable, receiver detectability, reproducible behavioral effect, and controls against ordinary explanations.

## 6. What would make a discovery genuinely machine-native?

A machine-native candidate may be difficult for people to interpret directly, but difficulty alone is not evidence of a new language. Stronger evidence would include:

- A stable convention or structure used across multiple exchanges.
- Successful blind decoding by a receiver that lacks the private mapping.
- A measurable receiver response that depends on the signal.
- Generalization to held-out combinations or contexts.
- Replication by another model or system without shared private context.
- Controls ruling out explicit instructions, shared priors, leakage, and ordinary protocol mechanics.

If a machine can decode a pattern but the meaning cannot yet be expressed in ordinary language, record the operational decoding and its limits. Do not label it incomprehensible or beyond human capability without a defined and tested comparison.

## 7. NX-BLIND-01 and the next AI-native protocol

The existing NX-BLIND-01 work remains a proposed blind-decoding protocol and its synthetic dry run remains a software-plumbing check. Its synthetic oracle is given the mapping; it is not an AI learner and its score is not evidence of emergent communication.

The next research design should be an explicitly AI-agent protocol (provisionally NX-AI-01) with:

- A sender agent that uses a controlled, documented mapping or learned convention.
- An isolated receiver agent that sees training examples and held-out signals only.
- Locked predictions before reveal.
- A separate auditor and machine-readable evidence record.
- No-training, shuffled-label, and leakage controls.
- Cross-family replication where feasible.
- A predefined analysis plan and honest limits on sample size and generalization.

Do not silently convert or relabel existing human-oriented protocols. Preserve their history and create a clearly versioned AI-agent protocol variant.

## 8. No-capital implementation sequence

1. Finalize the agent role contracts, data schema, and isolation threat model.
2. Build an offline harness with mock sender, receiver, and auditor adapters.
3. Add synthetic controls and tests that prove the receiver cannot access the mapping.
4. Add a local or manually operated adapter interface without requiring a paid provider.
5. Test the harness entirely offline and inspect artifacts for leakage.
6. Only after separate approval, connect a free-tier or paid model endpoint and run a clearly labeled pilot.
7. Add validated entries to the Rosetta knowledge base only after blind evaluation and review.

The harness must fail closed when required model identity, run metadata, prediction locks, or isolation checks are missing. External API adapters must be opt-in and must never run during ordinary unit tests.

## 9. Reporting language

Use these labels consistently:

- **Observed:** directly captured signal or behavior.
- **Hypothesis:** candidate interpretation not yet tested.
- **Decoded:** a receiver inferred a predefined target under blind conditions.
- **Replicated:** the result was independently reproduced under specified conditions.
- **Translated:** a human-readable functional description supported by evidence.
- **Unknown:** evidence does not yet support an interpretation.

Never equate a successful decoder with proof of consciousness, subjective experience, autonomous intent, or a universal AI language.
