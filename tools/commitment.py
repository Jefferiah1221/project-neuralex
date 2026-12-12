#!/usr/bin/env python3
"""
Commitment verification utility for JSON mapping files.

This verifies byte commitment integrity only. It does not verify semantic
meaning, correctness, or validity of a mapping. Keep actual blind-test
mappings private until predictions are locked.
"""
import hashlib
import json
import os
import sys


def canonicalize(obj) -> bytes:
    """Return deterministic UTF-8 JSON bytes with sorted keys and compact separators."""
    canonical = json.dumps(
        obj,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )
    return canonical.encode("utf-8")


def compute_sha256(data: bytes) -> str:
    """Return the hexadecimal SHA-256 digest of data."""
    return hashlib.sha256(data).hexdigest()


def compute_hex_bytes(data: bytes) -> str:
    """Return a space-separated hex representation of every byte in data."""
    return " ".join(f"{byte:02x}" for byte in data)


def flip_low_bit_first_byte(data: bytes) -> bytes:
    """Flip the least-significant bit of the first byte; leave empty input unchanged."""
    if not data:
        return data
    mutated = bytearray(data)
    mutated[0] ^= 0x01
    return bytes(mutated)


def main():
    if len(sys.argv) != 2:
        print(
            f"Usage: python {os.path.basename(sys.argv[0])} path/to/mapping.json",
            file=sys.stderr,
        )
        return 1

    filepath = sys.argv[1]
    if not os.path.isfile(filepath):
        print(f"Error: file not found — {filepath}", file=sys.stderr)
        return 1

    try:
        with open(filepath, "r", encoding="utf-8") as handle:
            obj = json.load(handle)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"Error: unable to read valid JSON — {exc}", file=sys.stderr)
        return 1

    try:
        canonical_bytes = canonicalize(obj)
    except (TypeError, ValueError) as exc:
        print(f"Error: JSON value cannot be canonicalized — {exc}", file=sys.stderr)
        return 1

    digest_hex = compute_sha256(canonical_bytes)
    byte_length = len(canonical_bytes)
    print(f"Canonical byte length : {byte_length}")
    print(f"SHA-256 digest        : {digest_hex}")
    print(f"Hex bytes             : {compute_hex_bytes(canonical_bytes)}")

    if byte_length:
        mutated_bytes = flip_low_bit_first_byte(canonical_bytes)
        mutated_digest = compute_sha256(mutated_bytes)
        print(f"Mutated byte length   : {len(mutated_bytes)}")
        print(f"Mutated SHA-256 digest: {mutated_digest}")
        print(f"Digests differ        : {digest_hex != mutated_digest}")
    else:
        print("Mutated byte length   : 0 (empty input — no mutation applied)")
        print("Mutated SHA-256 digest: (unchanged)")
        print("Digests differ        : False")

    print()
    print("WARNING:")
    print("  This tool verifies byte commitment integrity ONLY, not semantic meaning.")
    print("  Keep actual blind-test mappings private until predictions are locked.")
    print("  Do NOT commit actual mappings or unrevealed mapping digests.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
