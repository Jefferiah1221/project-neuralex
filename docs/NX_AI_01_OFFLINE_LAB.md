# NX-AI-01: Offline Agent Laboratory (Draft 0.3)

## Purpose

NX-AI-01 is a software rehearsal for a future AI-to-AI blind-decoding experiment. The sender is synthetic and the receivers are two transparent algorithmic baselines. It is **not a live AI experiment** and does not establish emergent communication.

## Roles and data flow

1. **Sender fixture:** privately chooses an opaque one-to-one token mapping, creates training and held-out messages, and retains the answer key in a caller-owned mode-0700 directory.
2. **Receiver packet:** an explicit allowlist containing task instructions, labeled training examples, and unlabeled held-out signals. It contains no sender mapping or answer key.
3. **Two receivers:** run separately in Docker containers as the unprivileged `nobody` identity, each with no network and a separate read-only input mount. The first uses direct per-token label consistency; the second uses per-occurrence candidate-constraint intersection. Each receives the same read-only packet but runs in a separate process and workspace.
4. **Prediction locks:** each receiver's predictions are independently written once and hashed. The harness verifies both receipts before comparing the two prediction sets.
5. **Auditor:** only after both locks verify and the decoders agree does the auditor open the private answer key and score the held-out predictions.

The two algorithms are independent implementations of the same simple inference principle, not independent AI models and not statistically independent evidence. Their agreement checks implementation diversity, not research replication.

## Synthetic task

The fixture uses a 4 × 4 attribute space. Eight opaque tokens encode four A-values and four B-values. The eight training combinations form a connected cycle; the remaining eight combinations are held out. Each combination is presented twice, once in each token order, producing 16 training and 16 held-out presentations.

Each token occurs in two labeled training examples. For each occurrence, its possible role/value is either the row's A label or B label. Intersecting these candidate pairs across occurrences identifies one role/value in this deliberately constructed graph. The first baseline instead collects each token's observed labels and finds the axis whose value is constant. The algorithms are coded differently but exploit the same identifiability property of the fixture.

The receiver is told the 4 × 4 candidate space. This is task metadata, not a hidden mapping; it also means this fixture does not test open-ended discovery of an unknown signal inventory.

## Run

Build the receiver image once from the repository root:

```bash
docker build --pull --file tools/Dockerfile.nx-ai-receiver --tag neuralex-nx-ai-receiver:local .
```

Then run the lab and tests:

```bash
python scripts/run_nx_ai_lab.py
python -m unittest tests.test_nx_ai_lab tests.test_schema_contracts -v
```

The receiver requires Docker Engine and permission to use its daemon. If Docker or the image is unavailable, the harness fails closed; it does not fall back to a same-process or weaker subprocess receiver. GitHub Actions builds the image before running the test suite. The image base is `python:3.12-slim-bookworm`; each run records the resulting image ID for provenance.

The Docker build pulls the public Python base image. At runtime the receiver container has no network access. The receiver is launched as the unprivileged `nobody` UID/GID with a read-only root filesystem, all Linux capabilities dropped, no-new-privileges, and bounded CPU, memory, process count, file size, open files, and core dumps. Its only host bind mounts are a read-only input directory containing the packet and a separate writable output directory. A small private tmpfs is used for temporary files. The sender mapping and answer key are not mounted into the container.

Without `--output-dir`, sender-private artifacts are created in a temporary mode-0700 directory and removed at exit. If an output directory is supplied, it is made mode 0700 and private artifacts are mode 0600. Never commit or publicly share that directory.

## Controls and invariants

- Receiver packet has a strict allowlist; unexpected top-level or row fields are rejected.
- Receiver sees only a read-only packet and has no mapping or answer-key parameter.
- Both decoders run in separate containers under the unprivileged UID/GID, each with no network, read-only root, separate read-only input and writable output mounts.
- A dedicated test passes a private sentinel path to the receiver and verifies that it cannot read it.
- No-training controls must abstain.
- Shuffled-label controls must not retain perfect decoding.
- Both receivers must agree across a range of synthetic sender seeds.
- Each prediction set is locked separately; comparison occurs only after both lock receipts verify.
- Auditor checks both locks before opening the answer key.
- Parent validates receiver output size, field allowlist, decoder identity, unique trial IDs, and exact held-out ID coverage.

## Security limitations

This is a substantially stronger boundary for the fixed synthetic receiver, but it is **not a virtual machine or a guarantee against kernel/container-runtime vulnerabilities**:

- Containers share the host kernel. The Docker daemon and host administrator remain trusted components.
- The container image includes the fixed receiver worker and baseline module. The host mounts only the read-only receiver packet and a separate writable prediction-output directory.
- The container has no network, a read-only root filesystem, dropped capabilities, no-new-privileges, bounded memory/CPU/process count, file size and descriptor limits, and a private temporary tmpfs.
- Docker's storage I/O throughput is not separately throttled. File size and output size are bounded, but this is not a complete host-wide resource policy.
- The image base tag is a public upstream tag; the resulting image ID is recorded, but a future production deployment should pin and audit the base image digest.
- This harness is intended for fixed, reviewed synthetic code, not arbitrary hostile code or live hosted-model adapters.
- A future hosted-model adapter needs a separately designed, tightly scoped provider-egress path. It must never receive sender-private material.
- The synthetic signal convention was deliberately designed by the fixture, not discovered in deployed AI systems.

Before running untrusted receiver code or live model adapters, obtain independent container-security review, pin the base image digest, add storage I/O quotas, verify the Docker daemon configuration, and design auditable provider egress separately.

## Related readiness artifacts

- The receiver-packet and Rosetta-entry schemas are validated against JSON Schema Draft 2020-12 by `tests/test_schema_contracts.py`.
- The future live-study design is in `docs/NX_AI_01_PREREGISTRATION_DRAFT.md`. It is a planning draft only and has not been frozen or submitted.
- Independent review scope and current status are recorded in `docs/reviews/INDEPENDENT_REVIEW_BRIEF.md` and `docs/reviews/REVIEW_STATUS.md`.

## Next engineering stage

1. Pin and audit the receiver base-image digest, add storage I/O quotas, and independently review the Docker daemon/container configuration.
2. Complete independent adversarial review of exact PR #13, #14, and #15 source revisions.
3. Freeze the selected live-study tier, task-space design, sample size, success thresholds, and analysis plan only after review.
4. Complete a full synthetic operator rehearsal including exact signal matching, commitments, prediction locks, and auditor scoring.
5. Only after separate approval, implement opt-in model-provider adapters. They must never run in ordinary CI or unit tests.
