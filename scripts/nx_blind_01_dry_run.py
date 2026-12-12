#!/usr/bin/env python3
"""Run a synthetic-only NX-BLIND-01 pipeline rehearsal; not experimental evidence."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path
import stat
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import commitment  # noqa: E402
import generate_nx_blind_mapping as mapping_tool  # noqa: E402
import lock_predictions  # noqa: E402
import nx_blind_01  # noqa: E402


RUN_ID = "NX-BLIND-01-SYNTHETIC-DRY-RUN"
FIELDNAMES = [
    "run_id", "trial_id", "token_1", "token_2",
    "predicted_A_value", "predicted_B_value",
    "confidence_1_to_5", "prediction_timestamp_utc",
    "receiver_model_provider", "receiver_model_version", "interface",
    "notes_non_sensitive",
]


def run_dry_run(output_dir=None):
    """Exercise schedule, mapping, signals, lock, commitment, and scoring offline."""
    temporary = tempfile.TemporaryDirectory() if output_dir is None else None
    root = Path(temporary.name if temporary else output_dir)
    root.mkdir(parents=True, exist_ok=True)
    private_mapping_path = root / "private-mapping.json"
    public_manifest_path = root / "mapping-manifest.json"
    receiver_csv_path = root / "synthetic-receiver-predictions.csv"
    locked_predictions_path = root / "locked-predictions.json"
    lock_receipt_path = root / "prediction-lock-receipt.json"

    try:
        # Fixed public seeds make schedule generation reproducible. The mapping
        # remains randomly generated and is kept only in this temporary directory.
        schedule = nx_blind_01.create_phase_schedules(
            "neuralex-synthetic-dry-run-split-v1",
            "neuralex-synthetic-dry-run-order-v1",
        )
        manifest, private_path, _ = mapping_tool.create_mapping_files(
            private_mapping_path, public_manifest_path
        )
        mapping = json.loads(private_path.read_text(encoding="utf-8"))
        value_to_symbol = {value: symbol for symbol, value in mapping.items()}

        # Simulated oracle receiver: decodes using the hidden mapping. This
        # intentionally tests plumbing only; it is not a model or learning result.
        rows = []
        expected_by_meaning = {}
        for trial in schedule["test_schedule"]:
            signal = nx_blind_01.build_signal(
                mapping, trial["meaning"], trial["order"]
            )
            decoded = [mapping[symbol] for symbol in signal]
            if trial["order"] == "AB":
                a_value, b_value = decoded
            else:
                b_value, a_value = decoded
            prediction = (int(a_value[1:]) - 1, int(b_value[1:]) - 1)
            expected_by_meaning.setdefault(tuple(trial["meaning"]), []).append(prediction)
            rows.append({
                "run_id": RUN_ID,
                "trial_id": trial["trial_id"],
                "token_1": signal[0],
                "token_2": signal[1],
                "predicted_A_value": a_value,
                "predicted_B_value": b_value,
                "confidence_1_to_5": "5",
                "prediction_timestamp_utc": "2026-12-12T00:00:00Z",
                "receiver_model_provider": "synthetic-oracle",
                "receiver_model_version": "fixture-v1",
                "interface": "offline-dry-run",
                "notes_non_sensitive": "Synthetic oracle; not an AI-agent trial.",
            })

        with receiver_csv_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
            writer.writeheader()
            writer.writerows(rows)

        receipt, locked_path, receipt_path = lock_predictions.create_prediction_lock(
            receiver_csv_path, locked_predictions_path, lock_receipt_path, RUN_ID
        )

        # Independently recompute the mapping commitment from exact canonical bytes.
        canonical_mapping = commitment.canonicalize(mapping)
        recomputed_digest = commitment.compute_sha256(canonical_mapping)
        if recomputed_digest != manifest["mapping_sha256"]:
            raise AssertionError("mapping commitment did not verify")
        if len(canonical_mapping) != manifest["canonical_byte_length"]:
            raise AssertionError("mapping canonical byte length did not verify")

        locked = json.loads(locked_path.read_text(encoding="utf-8"))
        if len(locked["predictions"]) != 32 or receipt["prediction_count"] != 32:
            raise AssertionError("prediction lock did not contain exactly 32 rows")

        # Check both phases contain four presentations per meaning and balanced order.
        for phase_key in ("training_schedule", "test_schedule"):
            phase_rows = schedule[phase_key]
            if len(phase_rows) != 32:
                raise AssertionError(f"{phase_key} must contain 32 rows")
            grouped = {}
            for row in phase_rows:
                grouped.setdefault(tuple(row["meaning"]), []).append(row["order"])
            if len(grouped) != 8 or any(
                orders.count("AB") != 2 or orders.count("BA") != 2
                for orders in grouped.values()
            ):
                raise AssertionError(f"{phase_key} order balance failed")

        scored = nx_blind_01.score_held_out(
            schedule["split"]["held_out_meanings"], expected_by_meaning
        )
        if len(scored) != 8 or not all(item["plurality_correct"] for item in scored):
            raise AssertionError("synthetic oracle did not score 8/8")

        private_mode = stat.S_IMODE(private_path.stat().st_mode)
        locked_mode = stat.S_IMODE(locked_path.stat().st_mode)
        receipt_mode = stat.S_IMODE(receipt_path.stat().st_mode)
        if private_mode != 0o600 or locked_mode != 0o600 or receipt_mode != 0o600:
            raise AssertionError("private artifact permissions are not 0600")
        public_manifest = json.loads(public_manifest_path.read_text(encoding="utf-8"))
        if "mapping" in public_manifest or any(
            value in public_manifest_path.read_text(encoding="utf-8")
            for value in mapping.values()
        ):
            raise AssertionError("public manifest appears to expose private mapping values")

        result = {
            "status": "PASS",
            "classification": "synthetic plumbing check only; not experimental evidence",
            "valid_split_count": len(nx_blind_01.enumerate_valid_splits()),
            "selected_split_index": schedule["split"]["selection_index_zero_based"],
            "training_presentations": len(schedule["training_schedule"]),
            "test_presentations": len(schedule["test_schedule"]),
            "training_meaning_types": len(set(row["meaning"] for row in schedule["training_schedule"])),
            "test_meaning_types": len(set(row["meaning"] for row in schedule["test_schedule"])),
            "order_balance": "2 AB + 2 BA per meaning in both phases",
            "mapping_commitment_verified": True,
            "prediction_lock_count": receipt["prediction_count"],
            "private_file_permissions": "0600",
            "synthetic_oracle_plurality_score": "8/8",
            "real_ai_or_human_participants": 0,
            "external_api_calls": 0,
            "network_calls": 0,
            "mapping_revealed_in_public_manifest": False,
        }
        return result
    finally:
        if temporary is not None:
            temporary.cleanup()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        help="optional local directory for private temporary artifacts; omit to auto-clean",
    )
    args = parser.parse_args()
    print(json.dumps(run_dry_run(args.output_dir), indent=2))


if __name__ == "__main__":
    main()
