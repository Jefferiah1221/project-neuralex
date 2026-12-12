#!/usr/bin/env python3
"""Validate receiver CSV predictions and create a private canonical lock file."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import stat

SYMBOLS = ("◇", "○", "△", "□", "☆", "⬡", "⊙", "✚")
REQUIRED_COLUMNS = (
    "run_id",
    "trial_id",
    "token_1",
    "token_2",
    "predicted_A_value",
    "predicted_B_value",
    "confidence_1_to_5",
    "prediction_timestamp_utc",
)
OPTIONAL_COLUMNS = {
    "receiver_model_provider",
    "receiver_model_version",
    "interface",
    "notes_non_sensitive",
}
ALLOWED_COLUMNS = set(REQUIRED_COLUMNS) | OPTIONAL_COLUMNS
EXPECTED_TEST_TRIAL_IDS = {f"TST-{index:02d}" for index in range(1, 33)}


def read_and_validate_csv(path, expected_signals=None, run_id=None):
    """Read the receiver template and validate predictions against the frozen trial IDs."""
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError("prediction CSV has no header")
        if len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError("prediction CSV contains duplicate column names")
        unexpected = [column for column in reader.fieldnames if column not in ALLOWED_COLUMNS]
        if unexpected:
            raise ValueError("prediction CSV contains unexpected columns: " + ", ".join(unexpected))
        missing = [column for column in REQUIRED_COLUMNS if column not in reader.fieldnames]
        if missing:
            raise ValueError("prediction CSV is missing columns: " + ", ".join(missing))
        rows = list(reader)

    if len(rows) != 32:
        raise ValueError(f"expected exactly 32 prediction rows, found {len(rows)}")

    seen_trial_ids = set()
    for row_number, row in enumerate(rows, start=2):
        if None in row:
            raise ValueError(f"row {row_number} has more values than the CSV header")
        trial_id = (row.get("trial_id") or "").strip()
        if not trial_id:
            raise ValueError(f"row {row_number} has an empty trial_id")
        if trial_id in seen_trial_ids:
            raise ValueError(f"duplicate trial_id: {trial_id}")
        seen_trial_ids.add(trial_id)

        token_1 = row.get("token_1")
        token_2 = row.get("token_2")
        if token_1 not in SYMBOLS or token_2 not in SYMBOLS or token_1 == token_2:
            raise ValueError(f"row {row_number} has invalid or repeated signal tokens")

        if row.get("predicted_A_value") not in {"A1", "A2", "A3", "A4"}:
            raise ValueError(f"row {row_number} has an invalid predicted_A_value")
        if row.get("predicted_B_value") not in {"B1", "B2", "B3", "B4"}:
            raise ValueError(f"row {row_number} has an invalid predicted_B_value")

        try:
            confidence = int(row.get("confidence_1_to_5", ""))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"row {row_number} has invalid confidence") from exc
        if confidence not in range(1, 6):
            raise ValueError(f"row {row_number} confidence must be from 1 through 5")

        timestamp = (row.get("prediction_timestamp_utc") or "").strip()
        try:
            parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError(f"row {row_number} has an invalid ISO 8601 timestamp") from exc
        if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
            raise ValueError(f"row {row_number} timestamp must include UTC timezone")

    if seen_trial_ids != EXPECTED_TEST_TRIAL_IDS:
        missing = sorted(EXPECTED_TEST_TRIAL_IDS - seen_trial_ids)
        unexpected = sorted(seen_trial_ids - EXPECTED_TEST_TRIAL_IDS)
        raise ValueError(
            f"prediction trial IDs do not match the frozen test schedule; "
            f"missing={missing}, unexpected={unexpected}"
        )
    if expected_signals is not None:
        if not isinstance(expected_signals, dict) or set(expected_signals) != {"run_id", "signals"}:
            raise ValueError("expected-signal manifest must contain exactly run_id and signals")
        if expected_signals["run_id"] != run_id:
            raise ValueError("expected-signal manifest run_id does not match the requested run_id")
        signal_rows = expected_signals["signals"]
        if not isinstance(signal_rows, list) or len(signal_rows) != 32:
            raise ValueError("expected-signal manifest must contain exactly 32 signals")
        signal_by_id = {}
        for item in signal_rows:
            if not isinstance(item, dict) or set(item) != {"trial_id", "signal"}:
                raise ValueError("expected-signal rows must contain exactly trial_id and signal")
            trial_id = item["trial_id"]
            signal = item["signal"]
            if not isinstance(trial_id, str) or not trial_id or trial_id in signal_by_id:
                raise ValueError("expected-signal trial IDs must be unique non-empty strings")
            if (
                not isinstance(signal, list) or len(signal) != 2
                or any(token not in SYMBOLS for token in signal)
                or signal[0] == signal[1]
            ):
                raise ValueError("expected signal must contain two distinct allowed tokens")
            signal_by_id[trial_id] = tuple(signal)
        if set(signal_by_id) != EXPECTED_TEST_TRIAL_IDS:
            raise ValueError("expected-signal manifest IDs do not match TST-01 through TST-32")
        for row in rows:
            if (row["token_1"], row["token_2"]) != signal_by_id[row["trial_id"]]:
                raise ValueError(f"row signal does not match sender schedule for {row['trial_id']}")
    return rows


def canonical_prediction_bytes(rows, run_id, protocol_revision="3"):
    """Return canonical UTF-8 JSON bytes for the exact submitted prediction record."""
    record = {
        "protocol": "NX-BLIND-01",
        "protocol_revision": str(protocol_revision),
        "run_id": run_id,
        "predictions": rows,
    }
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def write_exclusive(path, content, mode=0o600):
    """Create a new file without overwriting an existing path."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700 if mode == 0o600 else 0o755)
    if mode == 0o600 and (path.parent.stat().st_mode & 0o077):
        raise PermissionError(
            f"private artifact directory must not be group/world accessible: {path.parent}"
        )
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(content)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    os.chmod(path, mode)
    return path


def create_prediction_lock(
    input_csv, output_json, receipt_json, run_id, protocol_revision="3",
    expected_signals=None,
):
    """Create a private canonical prediction file and its digest receipt."""
    output_json = Path(output_json)
    receipt_json = Path(receipt_json)
    if output_json.resolve() == receipt_json.resolve():
        raise ValueError("prediction file and receipt paths must be different")
    if not isinstance(run_id, str) or not run_id.strip():
        raise ValueError("run_id must be a non-empty string")
    if not isinstance(protocol_revision, (str, int)) or not str(protocol_revision).strip():
        raise ValueError("protocol_revision must be a non-empty string or integer")

    rows = read_and_validate_csv(input_csv, expected_signals, run_id.strip())
    for row_number, row in enumerate(rows, start=2):
        if row.get("run_id") != run_id.strip():
            raise ValueError(f"row {row_number} run_id does not match the requested run_id")
    canonical_bytes = canonical_prediction_bytes(rows, run_id.strip(), protocol_revision)
    digest = hashlib.sha256(canonical_bytes).hexdigest()
    expected_signal_bytes = None
    expected_signal_digest = None
    if expected_signals is not None:
        expected_signal_bytes = json.dumps(
            expected_signals, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
        expected_signal_digest = hashlib.sha256(expected_signal_bytes).hexdigest()
    locked_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    receipt = {
        "protocol": "NX-BLIND-01",
        "protocol_revision": str(protocol_revision),
        "run_id": run_id.strip(),
        "prediction_count": len(rows),
        "predictions_file": output_json.name,
        "predictions_sha256": digest,
        "canonical_byte_length": len(canonical_bytes),
        "locked_at_utc_local_clock": locked_at,
        "timestamp_proof": None,
        "mapping_revealed": False,
        "signal_schedule_verified": expected_signals is not None,
        "expected_signal_manifest_sha256": expected_signal_digest,
        "expected_signal_manifest_canonical_byte_length": (
            len(expected_signal_bytes) if expected_signal_bytes is not None else None
        ),
        "note": "Local lock receipt only; create and verify an OpenTimestamps proof for the exact predictions file before revealing the mapping.",
    }
    receipt_bytes = (json.dumps(receipt, sort_keys=True, indent=2) + "\n").encode("utf-8")

    private_predictions = write_exclusive(output_json, canonical_bytes, 0o600)
    try:
        private_receipt = write_exclusive(receipt_json, receipt_bytes, 0o600)
    except Exception:
        private_predictions.unlink(missing_ok=True)
        raise
    return receipt, private_predictions, private_receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="receiver prediction CSV")
    parser.add_argument("--output", required=True, help="new canonical JSON prediction file")
    parser.add_argument("--receipt", required=True, help="new private lock receipt JSON")
    parser.add_argument("--run-id", required=True, help="unique pilot run identifier")
    parser.add_argument("--protocol-revision", default="3")
    parser.add_argument(
        "--expected-signals", required=True,
        help="private sender-side JSON manifest with run_id and exact trial_id/token pairs",
    )
    args = parser.parse_args()
    expected_path = Path(args.expected_signals)
    if expected_path.is_symlink() or not expected_path.is_file():
        raise SystemExit("Expected-signal manifest must be a regular non-symlink file.")
    if stat.S_IMODE(expected_path.stat().st_mode) & 0o077:
        raise SystemExit("Expected-signal manifest file must not be group/world accessible.")
    if expected_path.parent.stat().st_mode & 0o077:
        raise SystemExit("Expected-signal manifest directory must not be group/world accessible.")
    try:
        with open(expected_path, "r", encoding="utf-8") as handle:
            expected_signals = json.load(handle)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SystemExit(f"Unable to read expected-signal manifest: {exc}") from exc
    receipt, predictions_path, receipt_path = create_prediction_lock(
        args.input, args.output, args.receipt, args.run_id,
        args.protocol_revision, expected_signals,
    )
    print(f"Canonical prediction file created: {predictions_path}")
    print(f"Private lock receipt created: {receipt_path}")
    print(f"Prediction count: {receipt['prediction_count']}")
    print(f"SHA-256: {receipt['predictions_sha256']}")
    print("Next: timestamp the exact prediction file and verify the proof before mapping reveal.")


if __name__ == "__main__":
    main()
