# NX-AI-01: Offline Agent Laboratory (Draft 0.2)

## Purpose

NX-AI-01 is a software rehearsal for a future AI-to-AI blind-decoding experiment. The sender is synthetic and the receiver is a transparent rule-based baseline. It is **not** a live AI experiment and does not establish emergent communication.

## Roles and data flow

1. **Sender fixture:** privately chooses an opaque one-to-one token mapping, creates training and held-out messages, and retains the answer key in a caller-owned mode-0700 directory.
2. **Receiver:** receives a single read-only, allowlisted packet. It runs as the unprivileged `nobody` identity in a fresh Linux network namespace. The sender mapping and answer key are not mounted or copied into the receiver directory.
3. **Lock service:** after the receiver exits, the parent process writes predictions once and records a SHA-256 receipt.
4. **Auditor:** verifies the prediction hash and count before reading the private answer key and scoring held-out predictions.

The receiver packet and prediction output are serialized across a process boundary. The parent validates output fields and trial IDs before accepting predictions.

## Synthetic task

The fixture uses a 4 × 4 attribute space. Eight opaque tokens encode four A-values and four B-values. The eight training combinations form a connected cycle; the remaining eight combinations are held out. Each combination is presented twice, once in each token order, producing 16 training and 16 held-out presentations.

The receiver learns token-to-attribute associations from repeated labeled training edges. Because the training graph is connected and every token recurs across two examples, the baseline can infer the associated attribute and value. It then decodes the held-out unordered token pairs.

This construction is intentionally simple and transparent. It tests whether the harness preserves the boundary and correctly handles order-invariant composition; it does not claim that an AI system invented or independently learned a new language.

## Run

From the repository root on a Linux environment with passwordless sudo and the `unshare` and `setpriv` utilities:

```bash
python scripts/run_nx_ai_lab.py
python -m unittest tests.test_nx_ai_lab -v
```

The runner uses Python standard-library modules plus operating-system isolation utilities already present on the host. It makes no model API calls. The receiver is launched with an empty environment except for a minimal PATH and HOME, using isolated Python mode (`-I -S`). A fresh network namespace is created with `unshare --net`; the receiver identity is dropped to `nobody` with supplementary groups cleared. If these controls cannot be established, the run fails closed—there is no same-process fallback.

Without `--output-dir`, sender-private artifacts are created in a temporary mode-0700 directory and removed at exit. If an output directory is supplied, it is made mode 0700 and private artifacts are mode 0600. Never commit or publicly share that directory.

## Controls and invariants

- Receiver packet has a strict allowlist; unexpected top-level or row fields are rejected.
- Receiver sees only a read-only packet and has no mapping or answer-key parameter.
- Receiver runs under a distinct unprivileged UID; its network namespace is isolated.
- A dedicated test passes a private sentinel path to the receiver and verifies that it cannot read it.
- No-training control must abstain on every held-out item.
- Shuffled-label control must not retain perfect decoding.
- Prediction file is write-once; receipt hashes exact prediction bytes.
- Auditor checks the lock before opening the answer key.
- Parent validates receiver output size, schema shape, unique trial IDs, and exact held-out ID coverage.

## Security limitations

This is a meaningful OS-level boundary for the synthetic baseline, but **not a complete container or hostile-code sandbox**:

- No mount namespace or chroot is created. The receiver can still read other world-readable host files and repository source.
- The receiver can write to locations permitted to the unprivileged `nobody` account, including some shared temporary locations. The current worker is trusted, fixed repository code; do not run arbitrary user-supplied code in it.
- Network isolation applies to this local receiver process. A future hosted-model adapter would need a separately designed, tightly scoped network-egress path to its provider; it must never receive sender-private material.
- Isolation depends on Linux, correctly configured passwordless sudo, `unshare`, and `setpriv`. It fails closed if these prerequisites are absent.
- The model provider, model version, prompt, and decoding settings do not yet exist in this synthetic baseline.
- The synthetic signal convention was deliberately designed by the fixture, not discovered in deployed AI systems.

A schema, prompt omission, or same-process function signature is not proof of isolation. Before using real model adapters, upgrade this to a restricted container or mount namespace with an explicit read-only filesystem, no credentials, bounded resources, auditable network egress, and independently reviewed policy.

## Next engineering stage

1. Add a second independent baseline decoder and adversarial leakage fixtures.
2. Validate the Rosetta JSON Schemas and synthetic example automatically.
3. Add resource limits and stronger filesystem confinement (mount namespace/container).
4. Draft NX-AI-01 preregistered scoring, model metadata, and cross-family replication requirements.
5. Only after separate approval, implement opt-in model-provider adapters. They must never run in ordinary CI or unit tests.
