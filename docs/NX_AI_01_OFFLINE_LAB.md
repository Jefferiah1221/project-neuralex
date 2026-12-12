# NX-AI-01: Offline Agent Laboratory (Draft 0.1)

## Purpose

NX-AI-01 is a software rehearsal for a future AI-to-AI blind-decoding experiment. This first implementation uses a synthetic sender and a transparent rule-based receiver. It is **not** a live AI experiment and does not establish emergent communication.

## Roles

1. **Sender fixture:** privately chooses an opaque one-to-one token mapping, creates training and held-out messages, and retains the answer key.
2. **Receiver:** receives only a validated allowlisted packet containing labeled training examples and unlabeled held-out signals. The baseline receiver has no mapping or answer-key parameter.
3. **Lock service:** writes predictions once, records a SHA-256 receipt, and refuses to overwrite existing prediction artifacts.
4. **Auditor:** verifies the prediction hash and count before reading the private answer key and scoring held-out predictions.

## Synthetic task

The fixture uses a 4 × 4 attribute space. Eight opaque tokens encode four A-values and four B-values. The eight training combinations form a connected cycle; the remaining eight combinations are held out. Each combination is presented twice, once in each token order, producing 16 training and 16 held-out presentations.

The receiver learns token-to-attribute associations from repeated labeled training edges. Because the training graph is connected and every token recurs across two examples, the baseline can infer the associated attribute and value. It then decodes the held-out unordered token pairs.

This construction is intentionally simple and transparent. It tests whether the harness preserves the boundary and correctly handles order-invariant composition; it does not claim that an AI system invented or independently learned a new language.

## Run locally

From the repository root:

```bash
python scripts/run_nx_ai_lab.py
python -m unittest tests.test_nx_ai_lab -v
```

The runner uses only the Python standard library. It makes no network calls and does not call Gemini, Grok, or any other model API. Without `--output-dir`, private artifacts are created in a temporary directory and removed at exit. If an output directory is supplied, it is created with mode 0700 and private artifacts with mode 0600. Do not put that directory in version control or share it publicly.

## Controls and invariants

- Receiver packet has a strict allowlist; unexpected top-level or row fields are rejected.
- Receiver interface accepts only the receiver packet.
- No-training control must abstain on every held-out item.
- Shuffled-label control must not retain perfect decoding.
- Prediction file is write-once; receipt hashes exact prediction bytes.
- Auditor checks the lock before opening the answer key.
- Tests cover tampering, duplicate writes, reproducibility, and zero external calls.

## Security limitations

The current receiver executes in the same Python process as the harness. Passing only the packet is an application-level information boundary, not a secure sandbox. Python code in a shared process can access ambient files, memory, and environment if deliberately written to do so. A real model adapter must run in a separate restricted process or container with:

- a dedicated unprivileged user;
- read-only allowlisted receiver input and no mount of sender-private artifacts;
- minimal environment variables and no credentials;
- network disabled by default;
- no shared writable directories;
- explicit input/output serialization;
- independent audit of prompts, tool permissions, logs, and metadata.

A schema or omission from a prompt is not proof of isolation.

## Next engineering stage

1. Add JSON Schema validation tests using a vetted schema validator as a development-only dependency, or keep a documented standard-library structural validator.
2. Add a subprocess receiver runner with an explicit allowlisted environment and temporary read-only input.
3. Add a second independent baseline decoder and adversarial leakage fixtures.
4. Define NX-AI-01 preregistered scoring, model metadata, and replication requirements.
5. Only after separate approval, implement opt-in adapters for actual model providers. External adapters must never run in ordinary CI or unit tests.
