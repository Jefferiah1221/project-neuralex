#!/usr/bin/env python3
"""Verify deterministic SHA-256 commitments for JSON mapping files.

This utility verifies byte-level commitment integrity only. It does not
establish that a mapping is meaningful, correct, or successfully decoded.
Keep private mapping files private until the blind attempt is recorded.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any


def canonicalize(obj: Any) -> bytes:
    """Serialize JSON deterministically: sorted keys, compact separators,
    preserved Unicode, then UTF-8 encoding.
    """
    canonical = json.dumps(
        obj,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )
    return canonical.encode("utf-8")


def compute_sha256(data: bytes) -> str:
    """Return the lowercase hexadecimal SHA-256 digest."""
    return hashlib.sha256(data).hexdigest()


def compute_hex_bytes(data: bytes) -> str:
    """Return a space-separated hexadecimal representation of bytes."""
    return " ".join(f"{byte:02x}" for byte in data)


def flip_low_bit_first_byte(data: bytes) -> bytes:
    """Flip the least-significant bit of the first byte; empty input is unchanged."""
    if not data:
        return data
    mutated = bytearray(data)
    mutated[0] ^= 0x01
    return bytes(mutated)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print(
            f"Usage: python {Path(sys.argv[0]).name} path/to/mapping.json",
            file=sys.stderr,
        )
        return 2

    filepath = Path(args[0])
    if not filepath.is_file():
        print(f"Error: file not found — {filepath}", file=sys.stderr)
        return 2

    try:
        with filepath.open("r", encoding="utf-8") as handle:
            obj = json.load(handle)
        canonical_bytes = canonicalize(obj)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"Error: unable to read or canonicalize JSON — {exc}", file=sys.stderr)
        return 2

    digest = compute_sha256(canonical_bytes)
    print(f"Canonical byte length : {len(canonical_bytes)}")
    print(f"SHA-256 digest        : {digest}")
    print(f"Hex bytes             : {compute_hex_bytes(canonical_bytes)}")

    if canonical_bytes:
        mutated = flip_low_bit_first_byte(canonical_bytes)
        mutated_digest = compute_sha256(mutated)
        print(f"Mutated byte length   : {len(mutated)}")
        print(f"Mutated SHA-256 digest: {mutated_digest}")
        print(f"Digests differ        : {digest != mutated_digest}")
    else:
        print("Mutated byte length   : 0 (empty input — no mutation applied)")
        print("Mutated SHA-256 digest: (unchanged)")
        print("Digests differ        : False")

    print()
    print("WARNING: This verifies byte commitment integrity only, not semantic meaning.")
    print("Keep mapping files private until the blind attempt is recorded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
