#!/usr/bin/env python3
"""
Commitment verification utility for JSON mapping files.

PURPOSE
-------
This tool verifies the **byte commitment integrity** of a JSON mapping file.
It canonicalizes the file content using json.dumps with deterministic options,
computes its SHA-256 digest, and optionally demonstrates a one-byte mutation
negative control.

IMPORTANT WARNINGS
------------------
1. This verifies **byte commitment integrity only** — it does NOT verify
   the semantic meaning, correctness, or validity of the mapping's content.

2. Mapping files (e.g. NX003-C1 mappings) should **remain private** until
   the blind attempt is recorded. Do NOT commit actual NX003-C1 mapping
   data or its digest into this repository.

USAGE
-----
    python tools/commitment.py path/to/mapping.json

"""

import json
import hashlib
import sys
import os


def canonicalize(obj) -> bytes:
    """
    Canonicalize a Python object into deterministic bytes.

    - Sort keys alphabetically.
    - Compact separators (no extra whitespace).
    - Preserve Unicode (no ASCII escaping).

    Returns the exact bytes to hash.
    """
    canonical = json.dumps(
        obj,
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=False,
    )
    return canonical.encode('utf-8')


def compute_sha256(data: bytes) -> str:
    """Return the hexadecimal SHA-256 digest of *data*."""
    return hashlib.sha256(data).hexdigest()


def compute_hex_bytes(data: bytes) -> str:
    """Return a space-separated hex representation of every byte in *data*."""
    return ' '.join(f'{b:02x}' for b in data)


def flip_low_bit_first_byte(data: bytes) -> bytes:
    """
    Mutate exactly one byte: flip the low bit of the first byte.

    If *data* is empty, return it unchanged (with a warning).
    """
    if not data:
        return data  # cannot mutate empty data

    mutated = bytearray(data)
    mutated[0] ^= 0x01  # flip the least-significant bit
    return bytes(mutated)


def main():
    if len(sys.argv) != 2:
        print(
            f'Usage: python {os.path.basename(sys.argv[0])} path/to/mapping.json',
 file=sys.stderr,
        )
 sys.exit(1)

 filepath = sys.argv[1]

    if not os.path.isfile(filepath):
        print(f'Error: file not found — {filepath}', file=sys.stderr)
 sys.exit(1)

 raw = open(filepath, 'r', encoding='utf-8').read()

    try:
 obj = json.loads(raw)
    except json.JSONDecodeError as exc:
        print(f'Error: invalid JSON — {exc}', file=sys.stderr)
 sys.exit(1)

 canonical_bytes = canonicalize(obj)
 digest_hex = compute_sha256(canonical_bytes)
 hex_bytes = compute_hex_bytes(canonical_bytes)
 byte_length = len(canonical_bytes)

    print(f'Canonical byte length : {byte_length}')
    print(f'SHA-256 digest        : {digest_hex}')
    print(f'Hex bytes             : {hex_bytes}')

    # One-byte negative control
    if byte_length > 0:
 mutated_bytes = flip_low_bit_first_byte(canonical_bytes)
 mutated_digest = compute_sha256(mutated_bytes)
        differs = digest_hex != mutated_digest
        print(f'Mutated byte length   : {len(mutated_bytes)}')
        print(f'Mutated SHA-256 digest: {mutated_digest}')
        print(f'Digests differ        : {differs}')
    else:
        print('Mutated byte length   : 0 (empty file — no mutation applied)')
        print('Mutated SHA-256 digest: (unchanged)')
        print('Digests differ        : False')

    print()
    print('WARNING:')
    print('  This tool verifies byte commitment integrity ONLY, not semantic')
    print('  meaning. Mapping files should remain private until the blind')
    print('  attempt is recorded.')
    print('  Do NOT write any actual NX003-C1 mapping or its digest into this')
    print('  repository.')


if __name__ == '__main__':
    main()
