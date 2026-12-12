#!/usr/bin/env python3
"""Run the offline NX-AI-01 synthetic sender/receiver/auditor harness."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import nx_ai_lab  # noqa: E402


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=20261212)
    parser.add_argument("--output-dir")
    args = parser.parse_args()
    print(json.dumps(nx_ai_lab.run_lab(args.seed, args.output_dir), indent=2))
