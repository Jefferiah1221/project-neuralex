# NX-AI-01: Offline Agent Laboratory (Draft 0.3)

## Purpose

NX-AI-01 is a software rehearsal for a future AI-to-AI blind-decoding experiment. The sender is synthetic and the receivers are two transparent algorithmic baselines. It is **not a live AI experiment** and does not establish emergent communication.

## Roles and data flow

1. **Sender fixture:** privately chooses an opaque one-to-one token mapping, creates training and held-out messages, and retains the answer key in a caller-owned mode-0700 directory.
2. **Receiver packet:** an explicit allowlist containing task instructions, labeled training examples, and unlabeled held-out signals. It contains no sender mapping or answer key.
3. **Two receivers:** run separately under the unprivileged `nobody` identity in fresh Linux network namespaces. The first uses direct per-token label consistency; the second uses per-occurrence candidate-constraint intersection. Each receives the same read-only packet but runs in a separate process and workspace.
4. **Prediction locks:** each receiver's predictions are independently written once and hashed. The harness verifies both receipts before comparing the two prediction sets.
5. **Auditor:** only after both locks verify and the decoders agree does the auditor open the private answer key and score the held-out predictions.

The two algorithms are independent implementations of the same simple inference principle, not independent AI models and not statistically independent evidence. Their agreement checks implementation diversity, not research replication.

## Synthetic task

The fixture uses a 4 × 4 attribute space. Eight opaque tokens encode four A-values and four B-values. The eight training combinations form a connected cycle; the remaining eight combinations are held out. Each combination is presented twice, once in each token order, producing 16 training and 16 held-out presentations.

Each token occurs in two labeled training examples. For each occurrence, its possible role/value is either the row's A label or B label. Intersecting these candidate pairs across occurrences identifies one role/value in this deliberately constructed graph. The first baseline instead collects each token's observed labels and finds the axis whose value is constant. The algorithms are coded differently but exploit the same identifiability property of the fixture.

The receiver is told the 4 × 4 candidate space. This is task metadata, not a hidden mapping; it also means this fixture does not test open-ended discovery of an unknown signal inventory.

## Run

From the repository root on Linux with passwordless sudo and the `unshare`, `setpriv`, and `prlimit` utilities:

```bash
python scripts/run_nx_ai_lab.py
python -m unittest tests.test_nx_ai_lab -v
```

The runner uses Python standard-library modules plus operating-system utilities already present on the host. It makes no model API calls. Each receiver is launched with a minimal environment and isolated Python mode (`-I -S`), a fresh network namespace (`unshare --net`), and dropped to the unprivileged `nobody` identity with supplementary groups cleared. Resource limits include CPU time, address space, process count, file size, open files, and core dumps. `TMPDIR` points to the receiver's own workspace. If prerequisites or isolation fail, the run fails closed—there is no same-process fallback.

Without `--output-dir`, sender-private artifacts are created in a temporary mode-0700 directory and removed at exit. If an output directory is supplied, it is made mode 0700 and private artifacts are mode 0600. Never commit or publicly share that directory.

## Controls and invariants

- Receiver packet has a strict allowlist; unexpected top-level or row fields are rejected.
- Receiver sees only a read-only packet and has no mapping or answer-key parameter.
- Both decoders run under a distinct unprivileged UID in separate processes and network namespaces.
- A dedicated test passes a private sentinel path to the receiver and verifies that it cannot read it.
- No-training controls must abstain.
- Shuffled-label controls must not retain perfect decoding.
- Both receivers must agree across a range of synthetic sender seeds.
- Each prediction set is locked separately; comparison occurs only after both lock receipts verify.
- Auditor checks both locks before opening the answer key.
- Parent validates receiver output size, field allowlist, decoder identity, unique trial IDs, and exact held-out ID coverage.

## Security limitations

This is a stronger OS-level boundary for trusted, fixed synthetic code, but **not a complete container or hostile-code sandbox**:

- No mount namespace, chroot, or filesystem remount confinement is created. The receiver can still read other world-readable host files.
- The unprivileged worker can write to locations permitted to the `nobody` account. The configured `TMPDIR` is private, but this does not block hard-coded writes to other permitted paths.
- Resource limits are per-process limits and are not a complete cgroup quota or guarantee against all host resource exhaustion.
- Network isolation applies to these local receiver processes. A future hosted-model adapter needs a separately designed, tightly scoped network-egress path to its provider; it must never receive sender-private material.
- Isolation depends on Linux, correctly configured passwordless sudo, `unshare`, `setpriv`, and `prlimit`. It fails closed if these prerequisites are absent.
- The two decoders are not independent AI systems. Both are simple algorithms designed with knowledge of the synthetic task.
- The synthetic signal convention was deliberately designed by the fixture, not discovered in deployed AI systems.

Before using real model adapters or untrusted code, upgrade this to a restricted container or mount namespace with an explicit read-only filesystem, private writable output mount, no credentials, cgroup resource limits, auditable network egress, and independent security review.

## Related readiness artifacts

- The receiver-packet and Rosetta-entry schemas are validated against JSON Schema Draft 2020-12 by `tests/test_schema_contracts.py`.
- The future live-study design is in `docs/NX_AI_01_PREREGISTRATION_DRAFT.md`. It is a planning draft only and has not been frozen or submitted.
- Independent review scope and current status are recorded in `docs/reviews/INDEPENDENT_REVIEW_BRIEF.md` and `docs/reviews/REVIEW_STATUS.md`.

## Next engineering stage

1. Add a restricted mount/container boundary and cgroup resource limits before any untrusted receiver code or live model adapter.
2. Complete independent adversarial review of exact PR #13, #14, and #15 source revisions.
3. Freeze the selected live-study tier, task-space design, sample size, success thresholds, and analysis plan only after review.
4. Complete a full synthetic operator rehearsal including exact signal matching, commitments, prediction locks, and auditor scoring.
5. Only after separate approval, implement opt-in model-provider adapters. They must never run in ordinary CI or unit tests.
