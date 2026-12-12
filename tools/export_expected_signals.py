#!/usr/bin/env python3
"""Create a private expected-signal manifest from the sender's schedule and mapping."""
import argparse
import json
import os
from pathlib import Path
import stat

from generate_nx_blind_mapping import SYMBOLS, VALUES, write_exclusive
from nx_blind_01 import build_signal

EXPECTED_IDS = {f"TST-{index:02d}" for index in range(1, 33)}


def _require_private_file(path: Path, label: str) -> None:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"{label} must be a regular non-symlink file")
    if stat.S_IMODE(path.stat().st_mode) & 0o077:
        raise PermissionError(f"{label} must not be group/world accessible")
    if path.parent.stat().st_mode & 0o077:
        raise PermissionError(f"{label} parent directory must not be group/world accessible")


def export_expected_signals(schedule_path, mapping_path, output_path, run_id):
    """Export only trial IDs and raw token pairs; never export meanings or mapping."""
    schedule_path = Path(schedule_path)
    mapping_path = Path(mapping_path)
    output_path = Path(output_path)
    if not isinstance(run_id, str) or not run_id.strip():
        raise ValueError("run_id must be a non-empty string")
    _require_private_file(schedule_path, "sender schedule")
    _require_private_file(mapping_path, "private mapping")

    schedule = json.loads(schedule_path.read_text(encoding="utf-8"))
    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
    if not isinstance(mapping, dict) or set(mapping) != set(SYMBOLS) or set(mapping.values()) != set(VALUES):
        raise ValueError("private mapping is not the required eight-symbol bijection")
    test_schedule = schedule.get("test_schedule") if isinstance(schedule, dict) else None
    if not isinstance(test_schedule, list) or len(test_schedule) != 32:
        raise ValueError("sender schedule must contain exactly 32 test presentations")

    seen = set()
    signals = []
    for row in test_schedule:
        if not isinstance(row, dict):
            raise ValueError("test schedule row must be an object")
        trial_id = row.get("trial_id")
        if not isinstance(trial_id, str) or trial_id in seen:
            raise ValueError("test schedule trial IDs must be unique strings")
        seen.add(trial_id)
        signal = build_signal(mapping, row.get("meaning"), row.get("order"))
        signals.append({"trial_id": trial_id, "signal": list(signal)})
    if seen != EXPECTED_IDS:
        raise ValueError("sender schedule IDs must be exactly TST-01 through TST-32")

    manifest = {"run_id": run_id.strip(), "signals": signals}
    payload = (
        json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
        + "\\n"
    ).encode("utf-8")
    saved = write_exclusive(output_path, payload, 0o600)
    return {
        "output": str(saved),
        "signal_count": len(signals),
        "contains_mapping": False,
        "contains_meaning_labels": False,
        "mode": oct(stat.S_IMODE(saved.stat().st_mode)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schedule", required=True, help="private NX-BLIND-01 schedule JSON")
    parser.add_argument("--mapping", required=True, help="private symbol mapping JSON")
    parser.add_argument("--output", required=True, help="new private expected-signal manifest")
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    print(json.dumps(
        export_expected_signals(args.schedule, args.mapping, args.output, args.run_id),
        indent=2,
    ))


if __name__ == "__main__":
    main()
