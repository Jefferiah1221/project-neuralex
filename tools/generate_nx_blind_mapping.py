#!/usr/bin/env python3
"""Create a private mapping and private checksum for local checks.

For a publishable NX-BLIND-01 commitment, use nx_blind_01.py instead.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets

SYMBOLS = ("◇", "○", "△", "□", "☆", "⬡", "⊙", "✚")
VALUES = ("A1", "A2", "A3", "A4", "B1", "B2", "B3", "B4")


def canonicalize_mapping(mapping):
    """Return canonical UTF-8 JSON bytes; reject non-standard numeric values."""
    return json.dumps(
        mapping,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def generate_mapping():
    """Generate a fresh cryptographically strong random bijection."""
    values = list(VALUES)
    secrets.SystemRandom().shuffle(values)
    return dict(zip(SYMBOLS, values))


def write_exclusive(path, content, mode):
    """Create a new file without overwriting an existing path."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(content)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    os.chmod(path, mode)
    return path


def create_mapping_files(mapping_path, manifest_path):
    """Keep both files private. A bare digest can identify one of just 8! mappings."""
    mapping_path = Path(mapping_path)
    manifest_path = Path(manifest_path)
    if mapping_path.resolve() == manifest_path.resolve():
        raise ValueError("mapping and manifest paths must be different")

    mapping = generate_mapping()
    canonical_bytes = canonicalize_mapping(mapping)
    digest = hashlib.sha256(canonical_bytes).hexdigest()
    manifest = {
        "protocol": "NX-BLIND-01",
        "mapping_sha256": digest,
        "canonical_byte_length": len(canonical_bytes),
        "canonicalization": "UTF-8 JSON; sorted keys; compact separators; Unicode preserved; non-finite values prohibited",
        "mapping_generation": "Python secrets.SystemRandom backed by operating-system randomness",
        "mapping_revealed": False,
    }
    manifest_bytes = (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode("utf-8")

    private_path = write_exclusive(mapping_path, canonical_bytes, 0o600)
    try:
        digest_path = write_exclusive(manifest_path, manifest_bytes, 0o600)
    except Exception:
        private_path.unlink(missing_ok=True)
        raise
    return manifest, private_path, digest_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mapping-output", required=True, help="private mapping file path; must not be committed")
    parser.add_argument("--manifest-output", required=True, help="private checksum file path")
    args = parser.parse_args()
    create_mapping_files(args.mapping_output, args.manifest_output)
    print("Keep both files private. Use nx_blind_01.py for a publishable commitment.")


if __name__ == "__main__":
    main()
