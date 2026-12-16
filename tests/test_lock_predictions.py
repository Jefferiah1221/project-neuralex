"""Offline tests for receiver prediction validation and lock-file generation."""
import csv
import hashlib
import json
import pathlib
import stat
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import lock_predictions as lock  # noqa: E402

FIELDNAMES = [
    "run_id", "trial_id", "token_1", "token_2", "predicted_A_value",
    "predicted_B_value", "confidence_1_to_5", "prediction_timestamp_utc",
    "receiver_model_provider", "receiver_model_version", "interface",
    "notes_non_sensitive",
]


def make_rows(run_id="demo-run", count=32):
    symbols = list(lock.SYMBOLS)
    rows = []
    for index in range(count):
        rows.append({
            "run_id": run_id,
            "trial_id": f"TST-{index + 1:02d}",
            "token_1": symbols[index % 8],
            "token_2": symbols[(index + 1) % 8],
            "predicted_A_value": f"A{(index % 4) + 1}",
            "predicted_B_value": f"B{(index % 4) + 1}",
            "confidence_1_to_5": str((index % 5) + 1),
            "prediction_timestamp_utc": "2026-12-12T04:00:00Z",
            "receiver_model_provider": "synthetic",
            "receiver_model_version": "fixture",
            "interface": "unit-test",
            "notes_non_sensitive": "",
        })
    return rows


def write_csv(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)


def make_expected_signals(run_id="demo-run", rows=None):
    rows = rows if rows is not None else make_rows(run_id)
    return {
        "run_id": run_id,
        "signals": [
            {"trial_id": row["trial_id"], "signal": [row["token_1"], row["token_2"]]}
            for row in rows
        ],
    }


class TestPredictionLock(unittest.TestCase):
    def test_creates_private_canonical_file_and_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            source = root / "receiver.csv"
            output = root / "receiver-predictions.json"
            receipt_path = root / "prediction-lock.json"
            write_csv(source, make_rows())

            receipt, predictions_path, saved_receipt = lock.create_prediction_lock(
                source, output, receipt_path, "demo-run"
            )
            raw = predictions_path.read_bytes()
            parsed = json.loads(raw)

            self.assertEqual(receipt["prediction_count"], 32)
            self.assertEqual(len(parsed["predictions"]), 32)
            self.assertEqual(
                hashlib.sha256(raw).hexdigest(), receipt["predictions_sha256"]
            )
            self.assertEqual(len(raw), receipt["canonical_byte_length"])
            self.assertFalse(receipt["mapping_revealed"])
            self.assertEqual(stat.S_IMODE(predictions_path.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(saved_receipt.stat().st_mode), 0o600)
            self.assertEqual(json.loads(saved_receipt.read_text())["run_id"], "demo-run")

    def test_rejects_wrong_row_count(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            source = root / "receiver.csv"
            write_csv(source, make_rows(count=31))
            with self.assertRaisesRegex(ValueError, "expected exactly 32"):
                lock.create_prediction_lock(
                    source, root / "predictions.json", root / "receipt.json", "demo-run"
                )

    def test_locks_only_when_raw_signals_match_sender_schedule(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            rows = make_rows()
            source = root / "receiver.csv"
            write_csv(source, rows)
            receipt, _, _ = lock.create_prediction_lock(
                source, root / "predictions.json", root / "receipt.json",
                "demo-run", expected_signals=make_expected_signals(rows=rows)
            )
            self.assertTrue(receipt["signal_schedule_verified"])
            expected_bytes = json.dumps(
                make_expected_signals(rows=rows), sort_keys=True,
                separators=(",", ":"), ensure_ascii=False,
            ).encode("utf-8")
            self.assertEqual(
                receipt["expected_signal_manifest_sha256"],
                hashlib.sha256(expected_bytes).hexdigest(),
            )
            self.assertEqual(
                receipt["expected_signal_manifest_canonical_byte_length"],
                len(expected_bytes),
            )

    def test_rejects_trial_with_signal_not_in_sender_schedule(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            rows = make_rows()
            source = root / "receiver.csv"
            write_csv(source, rows)
            expected = make_expected_signals(rows=rows)
            expected["signals"][0]["signal"] = ["○", "◇"]
            with self.assertRaisesRegex(ValueError, "does not match sender schedule"):
                lock.create_prediction_lock(
                    source, root / "predictions.json", root / "receipt.json",
                    "demo-run", expected_signals=expected
                )

    def test_rejects_wrong_but_unique_trial_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            source = root / "receiver.csv"
            rows = make_rows()
            rows[0]["trial_id"] = "fake-trial-01"
            write_csv(source, rows)
            with self.assertRaisesRegex(ValueError, "do not match the frozen test schedule"):
                lock.create_prediction_lock(
                    source, root / "predictions.json", root / "receipt.json", "demo-run"
                )

    def test_rejects_unexpected_header_columns(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            source = root / "receiver.csv"
            rows = make_rows()
            with open(source, "w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=FIELDNAMES + ["private_answer_key"])
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(ValueError, "unexpected columns"):
                lock.create_prediction_lock(
                    source, root / "predictions.json", root / "receipt.json", "demo-run"
                )

    def test_rejects_duplicate_header_columns(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            source = root / "receiver.csv"
            with open(source, "w", encoding="utf-8", newline="") as handle:
                handle.write(",".join(FIELDNAMES + ["run_id"]) + "\n")
            with self.assertRaisesRegex(ValueError, "duplicate column names"):
                lock.create_prediction_lock(
                    source, root / "predictions.json", root / "receipt.json", "demo-run"
                )

    def test_private_lock_requires_private_parent_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            public_dir = root / "public"
            public_dir.mkdir(mode=0o755)
            source = root / "receiver.csv"
            write_csv(source, make_rows())
            with self.assertRaisesRegex(PermissionError, "group/world accessible"):
                lock.create_prediction_lock(
                    source, public_dir / "predictions.json",
                    public_dir / "receipt.json", "demo-run"
                )

    def test_rejects_duplicate_trial_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            source = root / "receiver.csv"
            rows = make_rows()
            rows[1]["trial_id"] = rows[0]["trial_id"]
            write_csv(source, rows)
            with self.assertRaisesRegex(ValueError, "duplicate trial_id"):
                lock.create_prediction_lock(
                    source, root / "predictions.json", root / "receipt.json", "demo-run"
                )

    def test_rejects_run_id_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            source = root / "receiver.csv"
            write_csv(source, make_rows(run_id="other-run"))
            with self.assertRaisesRegex(ValueError, "run_id does not match"):
                lock.create_prediction_lock(
                    source, root / "predictions.json", root / "receipt.json", "demo-run"
                )

    def test_rejects_invalid_token_and_confidence(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            source = root / "receiver.csv"
            rows = make_rows()
            rows[0]["token_1"] = "NOT-A-TOKEN"
            write_csv(source, rows)
            with self.assertRaisesRegex(ValueError, "invalid or repeated signal tokens"):
                lock.create_prediction_lock(
                    source, root / "predictions.json", root / "receipt.json", "demo-run"
                )
            rows = make_rows()
            rows[0]["confidence_1_to_5"] = "8"
            write_csv(source, rows)
            with self.assertRaisesRegex(ValueError, "confidence must be"):
                lock.create_prediction_lock(
                    source, root / "predictions.json", root / "receipt.json", "demo-run"
                )

    def test_rejects_non_utc_or_naive_timestamp(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            source = root / "receiver.csv"
            rows = make_rows()
            rows[0]["prediction_timestamp_utc"] = "2026-12-12T04:00:00"
            write_csv(source, rows)
            with self.assertRaisesRegex(ValueError, "must include UTC"):
                lock.create_prediction_lock(
                    source, root / "predictions.json", root / "receipt.json", "demo-run"
                )

    def test_does_not_overwrite_existing_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            source = root / "receiver.csv"
            output = root / "predictions.json"
            receipt = root / "receipt.json"
            write_csv(source, make_rows())
            output.write_text("preserve", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                lock.create_prediction_lock(source, output, receipt, "demo-run")
            self.assertEqual(output.read_text(encoding="utf-8"), "preserve")
            self.assertFalse(receipt.exists())


if __name__ == "__main__":
    unittest.main()
