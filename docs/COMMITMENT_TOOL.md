# Commitment Verification Tool

## Overview

This repository includes a small, standard-library-only utility for verifying
the **byte commitment integrity** of JSON mapping files used in the
Project NEURALEX research.

## Files

| File | Purpose |
|------|---------|
| `tools/commitment.py` | Canonicalizes JSON, computes SHA-256, one-byte negative control |
| `tests/test_commitment.py` | Unit tests for the commitment utility |
| `docs/COMMITMENT_TOOL.md` | This documentation |

## Canonicalization

The tool uses Python's `json.dumps` with the following options to produce
deterministic output:

```python
json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
```

This means:

1. **Sorted keys** — object keys are ordered alphabetically.
2. **Compact separators** — no spaces after `:` or `,`.
3. **Unicode preserved** — non-ASCII characters are written as UTF-8,
   not escaped as `\uXXXX`.

The resulting string is then encoded to UTF-8 bytes:

```python
canonical_bytes = canonical.encode('utf-8')
```

These bytes are the **only** input to the SHA-256 hash function.

## Digest Scope

The SHA-256 digest covers the **exact canonical bytes** of the JSON mapping
after the above transformation. It does **not** cover:

- The original file content (whitespace, formatting, comments).
- Any file-level metadata (e.g., BOM).
- The semantic meaning or correctness of the mapping's content.

**This tool verifies byte commitment integrity only.** Two files with
different whitespace but identical data will produce the same digest.
Two files with identical whitespace but different data will produce
different digests.

## Non-finite values\n\nNon-standard JSON values such as `NaN` and infinity are prohibited with `allow_nan=False`. A mapping containing such a value is rejected rather than committed.\n\n## One-Byte Negative Control

As a negative control, the tool demonstrates that flipping a single bit
in the canonical bytes changes the digest:

1. Take the first byte of the canonical bytes.
2. Flip its least-significant bit (`byte ^= 0x01`).
3. Compute the SHA-256 digest of the mutated bytes.
4. Compare with the original digest.

In every non-empty case, the digests differ, confirming the hash function's
avalanche property.

## Usage

### Run the utility

```bash
python tools/commitment.py path/to/mapping.json
```

Output:

```
Canonical byte length : 42
SHA-256 digest        : a1b2c3...
Hex bytes             : 7b 22 6b 65 79 22 3a 22 76 61 6c 75 65 22 7d
Mutated byte length   : 15
Mutated SHA-256 digest: d4e5f6...
Digests differ        : True

WARNING:
  This tool verifies byte commitment integrity ONLY, not semantic
  meaning. Mapping files should remain private until the blind
  attempt is recorded.
  Do NOT write any actual NX003-C1 mapping or its digest into this
  repository.
```

### Run the tests

```bash
python -m unittest discover -s tests -v
```

Or run a single test file:

```bash
python -m unittest tests.test_commitment
```

### Test suite covers

- Canonical key ordering (alphabetical sort).
- Compact whitespace (no spaces around separators).
- Unicode preservation (no `\u` escapes).
- Deterministic digest (same object → same digest).
- SHA-256 consistency (matches `hashlib.sha256`).
- Empty file handling.
- One-byte mutation produces a different digest.
- Mutation only affects the first byte.

## Important Warnings

1. **This is a commitment integrity tool only.** It does **not** verify
   that a mapping file is semantically correct, well-formed beyond basic
   JSON, or meaningful.

2. **Mapping files should remain private** until the blind attempt is
   recorded. Do **not** commit actual NX003-C1 mapping data or its
   digest into this repository.

3. The utility uses **only** Python standard-library modules:
   `json`, `hashlib`, `sys`, `os`. No external dependencies are required.

## Commitment Integrity vs. Successful Decoding

| Concept | What it means |
|---------|--------------|
| **Commitment integrity** | The file's bytes have not been altered since canonicalization + hashing. |
| **Successful decoding** | The file is valid JSON and its contents are semantically correct. |

This tool only guarantees the former. A file can pass the commitment
check but still contain incorrect or meaningless data.
