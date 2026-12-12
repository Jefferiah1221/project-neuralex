# NX-BLIND-01 Synthetic Dry Run

The offline rehearsal exercises the complete software path without conducting an experiment.

## Run

From the repository root:

```bash
python scripts/nx_blind_01_dry_run.py
```

The script uses fixed public split/order seeds and a newly randomized synthetic mapping. By default, all artifacts are created in a temporary directory and removed automatically. For debugging only, an output directory may be supplied:

```bash
python scripts/nx_blind_01_dry_run.py --output-dir /secure/local/test-artifacts
```

Do not commit or share that directory: it contains a private synthetic mapping and prediction artifacts.

## What it verifies

- 72 qualifying splits are enumerated and one is selected deterministically.
- Training and test phases each contain 32 presentations across eight meaning types.
- Every meaning has two AB and two BA presentations in its phase.
- A fresh random synthetic mapping constructs distinct two-token signals.
- A synthetic oracle decodes those signals, explicitly testing signal/mapping plumbing only.
- The mapping digest and canonical byte length are independently recomputed.
- The 32-row synthetic prediction CSV passes the real prediction-lock validator.
- Private mapping, locked prediction, and receipt files have owner-only mode 0600.
- The public-safe mapping manifest does not disclose the mapping.
- The scoring helper returns 8/8 for the synthetic oracle.

## Interpretation limits

The synthetic oracle is given the mapping. Its 8/8 score is a plumbing check, not evidence that an AI agent learned a code, that communication emerged, or that a receiver can decode an unknown mapping. The rehearsal does not timestamp artifacts, contact a service, call a model API, recruit participants, or start a real trial. A successful run does not satisfy the independent-review or experiment-release gates.
