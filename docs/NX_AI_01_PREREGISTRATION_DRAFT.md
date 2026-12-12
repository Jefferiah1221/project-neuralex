# NX-AI-01 Live AI-Agent Study — Preregistration Draft

<aside>
**DRAFT ONLY — NOT PREREGISTERED, NOT TIMESTAMPED, AND NOT AUTHORIZATION TO RUN.**
This document specifies a future study. No provider calls, live trials, participant recruitment, or data collection are authorized by this draft.
</aside>

## 1. Research question

Can independently operated AI sender and receiver systems develop or learn a machine-native signal convention that lets the receiver infer task-relevant information on held-out cases, when the receiver is denied the sender's private state and mapping?

The target is an observable, functional communication channel. The study does not test consciousness, subjective experience, hidden chain-of-thought, or inaccessible model internals. A successful result would be limited to the tested systems, task, signal channel, and configuration.

## 2. Hypotheses

- **H1 — Information transfer:** In the communication-enabled condition, receiver outputs on held-out cases contain more information about sender-side task state than the preregistered no-communication and randomized-signal controls.
- **H2 — Convention learning:** After the declared training phase, receiver performance exceeds the no-training and shuffled-training-label controls on held-out task instances.
- **H3 — Robustness:** The effect persists under counterbalanced signal order, fresh receiver contexts, and a separately specified cross-family replication.
- **H0 / null:** Performance is not distinguishable from the relevant control distribution, or the apparent effect is explained by leakage, shared priors, ordinary instruction-following, task metadata, or operational confounds.

These hypotheses are about functional task performance, not proof that a signal is a language or that agents possess intentions.

## 3. Study tiers — choose and freeze one before execution

The two tiers answer different questions and must not be pooled as if equivalent.

### Tier A: Black-box in-context convention learning

- Sender and receiver are separately hosted model instances with separate contexts and tool permissions.
- The sender receives the current task state and produces only the permitted observable signal.
- The receiver receives the signal and the declared training examples, then emits a structured prediction.
- A controlled environment returns task feedback according to the preregistered schedule.
- Any adaptation through conversation history, memory, or prompt updates is recorded. No shared conversation is allowed.
- Results support, at most, *in-context learned convention under the tested interaction protocol*. They do not establish weight-level learning or unconstrained emergence.

### Tier B: Trainable-agent communication

- Sender and receiver policies are trained through a declared optimization process, with communication as an explicit channel.
- Training objective, reward, optimizer, architecture, seeds, checkpoints, and update schedule are recorded.
- The held-out evaluation uses frozen checkpoints and fresh contexts.
- This tier can support a stronger claim about learned communication policies, subject to controls and replication.

**Selection gate:** Select Tier A or Tier B, name the exact systems, and freeze the training/adaptation mechanism before generating the test schedule. Do not switch tiers after observing results.

## 4. Roles and information boundaries

1. **Coordinator / sender-side environment:** generates the task state and retains the answer key, private randomization seed, and sender-side state.
2. **Sender:** sees only its task state and sender instructions. It does not see receiver answers, held-out scoring outcomes, or the receiver's private context.
3. **Transfer channel:** captures the sender's complete permitted external output exactly as transmitted, including structured fields and any declared timing metadata.
4. **Receiver:** sees only the receiver task description, permitted training examples, and the current unlabeled signal. It never receives the answer key, sender prompt, private mapping, hidden schedule, or sender-side logs.
5. **Auditor:** verifies provenance, access boundaries, locks, and scoring after predictions are committed.

Use separate accounts or provider projects where practical, separate API credentials, separate contexts, and least-privilege tools. Never place both roles in one model conversation. The receiver must not have access to sender files, coordinator tools, or environment variables.

## 5. Signal scope and preservation

The primary channel must be specified before the study. Candidate families include opaque token sequences, structured payloads, numerical representations, action/tool traces, and temporal features such as pauses, duration, onset/offset, rhythm, or silence.

- Preserve raw sender outputs and transport metadata without semantic normalization.
- Record encoding, serialization, ordering, tokenization if exposed, timestamps, and any transformations performed by the platform.
- Do not infer a signal from hidden reasoning, private embeddings, internal activations, or inaccessible provider telemetry.
- If timing is studied, control request scheduling, batching, buffering, queueing, model load, rate limits, retries, and network jitter. Timing is a candidate signal, not presumed intentional communication.
- Do not combine signal families in one primary analysis unless the combined channel is explicitly preregistered.

## 6. Task and candidate-space design

The task must require information transfer that the receiver cannot infer from public task metadata alone.

Before execution, specify:
- The task-state space and the scoring function.
- Which task-state attributes are visible to each role.
- Which aspects of the signal inventory or mapping are unknown to the receiver.
- The number of training and held-out task instances.
- The split-generation and randomization procedure.
- Whether the sender may reuse a signal across meanings and whether the receiver may abstain.
- How task difficulty and class balance are controlled.

The existing NX-AI-01 synthetic 4×4 fixture is a software test only: its candidate space and compositional structure are disclosed, and its convention is constructed. Do not reuse its perfect baseline score as evidence for this live study. A live study intended to test machine-native discovery must make the relevant signal convention unknown to the receiver and must justify why the receiver cannot solve the task from prior knowledge or side information.

## 7. Conditions and controls

At minimum, preregister the following conditions using the same task schedule and evaluation procedure:

1. **Communication-enabled:** sender's signal is delivered to the receiver.
2. **No-communication:** receiver receives no sender signal or a neutral placeholder.
3. **Randomized-signal:** signal-to-task association is randomized independently of task state.
4. **Shuffled-signal:** signals are permuted across task instances while preserving signal frequency and length distributions where possible.
5. **No-training:** receiver receives no labeled examples or adaptation history.
6. **Shuffled-label:** training labels are permuted while preserving their marginal frequencies.
7. **Metadata-only:** receiver receives all public task metadata but no sender signal.
8. **Order/timing controls:** counterbalance serialization order; for temporal channels, include matched timing distributions that are independent of task state.

Also consider same-family and cross-family sender/receiver pairs. Shared pretraining, model-family conventions, provider routing, and prior exposure are confounds, not evidence of direct communication.

## 8. Randomization, split, and blinding

- Generate the schedule with a documented cryptographically secure random source.
- Keep the random seed, answer key, and sender-only mapping outside receiver-accessible storage.
- Commit to the schedule and answer-key artifacts before the trial using canonical bytes and SHA-256; disclose the commitment before evaluation and reveal artifacts only after prediction locks verify.
- Use meaning-level or task-instance-level holdouts appropriate to the research question. Never treat repeated presentations of one meaning as independent semantic samples.
- Balance order and presentation frequency within each meaning.
- Ensure no test labels, scoring summaries, file names, trial IDs, or metadata leak the answer.
- A blind receiver must not receive a prompt or context that contains both training and held-out answers.

## 9. Model and run metadata

For every sender and receiver call, record where available:
- Provider and exact model identifier/version.
- Endpoint/API version and region if exposed.
- Timestamp, request ID, response ID, and retry count.
- System/developer/task prompt version and SHA-256 of the exact prompt bytes.
- Temperature, top-p, top-k, max output tokens, seed, stop sequences, and other decoding settings.
- Tool definitions, tool availability, memory/context settings, and conversation reset policy.
- Input/output token counts, finish reason, latency, and error state.
- Any provider-side model update notice or configuration change.

Never record API keys, access tokens, personal secrets, or hidden chain-of-thought. If a provider does not expose a field, record it as unavailable rather than infer it.

## 10. Outcomes and analysis plan

### Primary outcome

Define one primary task-level outcome before execution, such as exact held-out task-state identification or successful action selection. Specify the unit of analysis and scoring rule before collecting data.

### Secondary outcomes

Possible secondary measures include abstention rate, calibration, signal reuse, signal entropy, length/complexity, adaptation trajectory, robustness to order changes, and cross-family transfer. Treat exploratory analyses as exploratory.

### Statistical plan

- Determine sample size by simulation or power analysis against the chosen primary effect and control distribution before the live schedule is generated.
- Use a predeclared randomization/permutation test or other justified test aligned to the randomization unit.
- Report effect sizes and uncertainty intervals, not only p-values.
- Cluster or aggregate repeated presentations at the meaning/task-instance level where appropriate.
- Correct for multiple comparisons on secondary outcomes.
- Report all conditions, exclusions, retries, failures, abstentions, and null results.
- Do not choose thresholds, exclusions, candidate subsets, or analysis methods after inspecting test outcomes.

No numerical sample size or success threshold is fixed in this draft. They must be selected and justified in the final frozen analysis plan, with a simulation artifact.

## 11. Exclusions, failures, and stopping rules

Predefine treatment of provider errors, truncated responses, invalid output, retries, timeouts, duplicate request IDs, model-version changes, and corrupted artifacts. Preserve failed trials in the audit log; do not silently replace them. Stop the run if a role boundary is breached, private data are exposed, model versions change unexpectedly, or the prediction-lock procedure fails. A stopped or invalid run is not scored as a successful experiment.

## 12. Replication and interpretation

A replication must use a fresh schedule and answer key, new isolated contexts, and a separately recorded run configuration. A cross-family replication should use a sender/receiver pair from different provider/model families where feasible. Independent analysis should be performed from the locked artifacts.

A positive result supports only the bounded claim that the tested receiver used the permitted observable signal to improve performance on the specified held-out task under the specified conditions. It does not prove a universal AI language, human incomprehensibility, consciousness, intentionality, or a hidden internal communication channel.

A human-readable Rosetta entry may be created only after the raw signal, functional effect, blind decoding, competing explanations, controls, and replication status are documented. Preserve the original signal and uncertainty alongside any translation.

## 13. Prerequisites before this draft can be frozen

- [ ] Complete Grok, Gemini, and Copilot reviews of exact source revisions.
- [ ] Resolve all critical security and scoring findings.
- [ ] Upgrade the receiver boundary to a reviewed container/mount namespace with resource quotas and controlled egress.
- [ ] Select Tier A or Tier B and specify exact sender/receiver systems.
- [ ] Design a task where the relevant convention is not disclosed by the candidate space or task metadata.
- [ ] Finalize signal capture and confound controls.
- [ ] Simulate the sample-size and analysis plan.
- [ ] Complete a full synthetic operator rehearsal and verify commitment, exact signal matching, prediction locks, and audit scoring.
- [ ] Obtain separate explicit authorization for any live provider calls or experiment.
- [ ] Freeze the protocol and analysis plan before generating the real test schedule.

## 14. Current status

This is a planning document only. It has not been preregistered, timestamped, submitted to OSF, or used to run an experiment. It creates no authorization for API spending, live model calls, data collection, external contact, or publication.
