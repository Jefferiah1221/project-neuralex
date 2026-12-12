# NEURALEX Static Audit — ChatGPT Review

**Review type:** Static source and documentation audit, with independent arithmetic checks.  
**Date:** 2026-12-12.  
**Scope:** Main-branch NX-BLIND-01 Revision 3 materials, draft PR #13 NX-AI-01 offline lab, draft PR #14 synthetic dry-run, and draft PR #15 prediction-lock hardening.  
**Not an external review:** This report is ChatGPT's own analysis. It is not Grok, Gemini, Copilot, or human approval.

## Executive verdict

| Area | Verdict | Basis |
|---|---|---|
| Offline synthetic software rehearsal | **GO for continued offline testing** | Synthetic harnesses, controls, and CI tests are present; results are strictly plumbing/algorithm checks. |
| Live AI-agent experiment readiness | **STOP / REVISE** | No live AI receiver has been tested; external independent reviews are incomplete; NX-AI-01 is not a hostile-code sandbox; final trial/schedule and operator checks remain. |
| Claims of a discovered machine-native language | **STOP** | No live AI-to-AI discovery or validated machine-native convention has been demonstrated. |
| Narrow public description of project status | **GO with explicit limits** | It is accurate to describe the project as an early-stage research effort with offline synthetic harnesses and a proposed blind protocol. |

## Independently reproduced statistical checks

### 72 qualifying splits

The 4 × 4 meaning space is the complete bipartite graph (K_{4,4}). A qualifying training split has degree two at every vertex and is connected, so it is a Hamiltonian 8-cycle. The number of Hamiltonian cycles in (K_{4,4}) is:

[
\frac{4!\,4!}{2\cdot 4}=\frac{576}{8}=72.
]

The denominator removes the four possible starting A-vertices and the two traversal directions. The complement of each such cycle is also a connected degree-two 8-cycle. The implementation enumerates all 8-edge subsets lexicographically and explicitly checks degrees and connectivity for both halves. Its stated count is mathematically consistent.

### Four-repeat plurality reference

For eight equally likely candidate meanings and four independent uniform guesses, the probability that one fixed true meaning is the unique plurality winner (ties incorrect) is counted by the only possible winning vote patterns:

- 4 votes for the true meaning: (1) sequence.
- 3 votes for it and 1 for another meaning: (4\times7=28) sequences.
- 2 votes for it and 2 votes split between two distinct other meanings: (inom{4}{2}\times7\times6=252) sequences.

Total favorable sequences: (1+28+252=281). Total sequences: (8^4=4096). Therefore:

[
P(\text{fixed true meaning is unique winner})=\frac{281}{4096}\approx6.86\%.
]

By symmetry, the probability that *some* candidate is the unique winner is (8\times281/4096=281/512\approx54.88\%). The protocol correctly distinguishes these quantities. This idealized reference assumes independent uniform guesses; correlated model outputs do not satisfy that null automatically.

### Token identifiability

In the connected degree-two training graph, each attribute value has exactly two incident labeled edges. The two labels on those edges share exactly one endpoint value. A token assigned to that attribute value appears in both edges, so its constant endpoint identifies its axis and value. The implementation and protocol description are consistent with this narrow identifiability argument. It does not establish that a real model will learn the mapping.

## Findings and judgment

### Critical — no live AI evidence exists

The NX-AI-01 receivers are algorithms written for a synthetic task, not AI models. The NX-BLIND-01 dry-run oracle is given the private mapping. Their perfect synthetic scores are expected fixture outcomes and must never be presented as evidence of emergent communication, AI-to-AI language, or machine-native discovery.

**Action:** Keep all results labeled synthetic. A live model adapter and live trial require a separately approved design, isolated contexts, model/version/configuration records, and a predeclared evaluation.

### Major — the two NX-AI-01 decoders are not independent scientific replications

The direct-consistency decoder and constraint-intersection decoder use different implementations, but both exploit the same deliberately constructed training graph and the same assumption that each token has a constant labeled endpoint across its two appearances. Their agreement is a useful implementation cross-check, not independent evidence of a convention, generalization across systems, or replication.

**Action:** Preserve this distinction in the lab report and all future result summaries. A later independent decoder should be developed without copying the same inference logic and evaluated on a task whose generative structure is not disclosed to it.

### Major — container isolation is improved but not a virtual machine

The synthetic worker now runs as unprivileged `nobody` in a Docker container with `--network none`, a read-only root filesystem, all capabilities dropped, no-new-privileges, a read-only packet mount, a separate writable output mount, a private tmpfs, and bounded CPU, memory, process count, file size, and open files. The sender mapping and answer key are not mounted. The private-file sentinel test checks that a sender-side host path is not visible inside the container. The image ID is recorded.

Remaining limitations: containers share the host kernel and trust the Docker daemon and host administrator. Storage I/O throughput is not separately throttled, and the base image is not pinned by digest. The container is intended for fixed reviewed synthetic code, not arbitrary hostile code or live hosted-model adapters.

**Action:** Keep the live adapter gate closed. Before untrusted code or live adapters, pin and audit the base image digest, add storage I/O quotas, review Docker daemon/seccomp configuration, and obtain independent container-security review. Design provider egress separately.

### Major — prediction-lock hardening was needed

The original NX-BLIND-01 lock validator checked row count and unique trial IDs but did not require the exact scheduled test IDs, did not verify each row's token pair against the sender-side schedule, accepted arbitrary extra CSV columns, and did not check that caller-supplied parent directories were private. These weaknesses could produce a valid-looking lock around the wrong trials or signals, or place private artifacts in an overly permissive directory.

**Action taken:** Draft PR #15 now requires exactly `TST-01` through `TST-32`, rejects duplicate/unexpected headers, requires private parent directories for lock artifacts and mapping files, and adds a private expected-signal exporter. The operator CLI requires an expected-signal manifest and verifies the exact token pair for every trial before locking. The manifest contains only trial IDs and raw token pairs—not meaning labels or mapping values. GitHub Actions run #223 passed 67 tests.

**Remaining gap:** The programmatic lock API leaves the expected-signal manifest optional so synthetic internal fixtures can continue to exercise the lock primitive; the operator-facing CLI requires it. Before a real trial, verify that operators use the CLI path, keep schedule/mapping/expected-signal files private, and independently audit the timestamp proof and sender log.

### Major — independent external reviews remain incomplete

- Grok issue #7 has a scope-update comment but no review findings.
- Gemini issue #8 contains one incomplete automated response. The visible response stops during a partial enumeration and supplies no complete derivation, verdict, or full report. It is not a completed review.
- Copilot Free can be used interactively with the prepared review brief, but cannot be launched as an unattended cloud agent from this environment.

No paid Grok/Gemini API workflow was triggered. The Grok/Gemini issue comments request review of PRs #13 and #14; PR #15 was created afterward and should also be included.

**Action:** Obtain complete, independent findings before any live experiment or preregistration. Do not treat model-generated review as human approval.

### Minor — README documentation paths

Several links in the PR #13 README pointed to directories whose actual Markdown documents are nested one level deeper (for example, `docs/PROTOCOL.md/PROTOCOL.md`). These links and the outdated singular-baseline status description have been corrected in the PR #13 branch.

### Minor — current task-space disclosure narrows the research claim

The NX-AI-01 receiver is told the full 4 × 4 candidate space. It is not discovering an unknown vocabulary or open-ended code. The NX-BLIND-01 protocol similarly tells the receiver the task space and allows it to infer the held-out complement. This is compatible with the narrow compositional-generalization question, but not with claims of discovering an unconstrained machine language.

**Action:** Keep the narrow question explicit. A future machine-native discovery study must define which aspects of the signal/task space are unknown to the receiver and how alternative explanations are excluded.

## Verification evidence observed

- PR #13 GitHub Actions run #260: **83 tests passed** with the Docker receiver image built in CI. This includes both isolated container decoder runs, private-file access probe, Draft 2020-12 schema conformance, and offline review-workflow preparation tests.
- PR #13 earlier run #240: 83 tests passed before the Docker container upgrade; run #257 exposed a Docker mount-option error and run #260 verified the correction.
- PR #15 GitHub Actions run #208: 62 tests passed.
- PR #14 prior synthetic rehearsal run #169: 58 tests passed, with the explicit limitation that its oracle knows the mapping.
- The CI log includes mock test messages resembling Gemini API activity. They are test fixtures, not proof of a live provider call.
- The review workflow was changed to check out main and the exact PR #13–#15 source branches, record their SHAs, and present all relevant code and documents to reviewers. The workflow was not dispatched from this session.
- No live model API call, live experiment, participant data collection, timestamp proof, OSF registration, public release, or merge was initiated during this audit.

## Remaining work before a live trial

1. Obtain complete Grok, Gemini, and Copilot reviews of the exact current source revisions. The updated workflow can run Gemini when dispatched with its configured Actions secret; Grok is explicitly opt-in because xAI API usage may incur charges. Copilot review availability and AI-credit cost must be confirmed before requesting it.
2. Audit the operator path end to end to ensure the expected-signal manifest is always supplied and private; the operator CLI requires it, while a lower-level programmatic lock primitive still permits omission for internal tests.
3. Pin and audit the Docker base-image digest, add storage I/O quotas, review daemon/seccomp configuration, and obtain independent container-security review before running untrusted receiver code or live model adapters.
4. Complete a full synthetic operator dry-run, including sender log, receiver CSV, exact signal matching, prediction lock, timestamp proof on a non-sensitive fixture, and auditor scoring.
5. Select the live-study tier, task-space design, model configuration, sample size, and success thresholds; simulate the analysis plan before freezing it.
6. Do not submit or timestamp the preregistration draft, call live provider APIs, or run a live experiment without the required separate authorization.

## Final interpretation

The project has made concrete progress on reproducible offline infrastructure. The strongest current result is that the software can construct a synthetic task, run two algorithmic receivers behind a limited OS boundary, lock their predictions, compare them, and score them without live APIs. That is useful engineering progress. It is not evidence that AI systems have invented or are using a new language.
