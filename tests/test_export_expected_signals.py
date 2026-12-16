"""Offline tests for private sender-side expected-signal manifests."""
import json
import pathlib
import stat
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import export_expected_signals
import generate_nx_blind_mapping
import nx_blind_01


class TestExpectedSignalExport(unittest.TestCase):
    def _inputs(self, root):
        mapping_path = root / "private-mapping.json"
        public_manifest = root / "mapping-commitment.json"
        _, mapping_path, _ = generate_nx_blind_mapping.create_mapping_files(
            mapping_path, public_manifest
        )
        schedule = nx_blind_01.create_phase_schedules("split-seed", "order-seed")
        schedule_path = root / "sender-schedule.json"
        schedule_path.write_text(json.dumps(schedule), encoding="utf-8")
        schedule_path.chmod(0o600)
        return schedule, schedule_path, mapping_path

    def test_exports_only_trial_ids_and_exact_raw_signal_pairs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            schedule, schedule_path, mapping_path = self._inputs(root)
            mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
            output = root / "expected-signals.json"
            result = export_expected_signals.export_expected_signals(
                schedule_path, mapping_path, output, "demo-run"
            )
            manifest = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(result["signal_count"], 32)
            self.assertEqual(stat.S_IMODE(output.stat().st_mode), 0o600)
            self.assertEqual(set(manifest), {"run_id", "signals"})
            self.assertEqual(manifest["run_id"], "demo-run")
            self.assertEqual(
                {row["trial_id"] for row in manifest["signals"]},
                {row["trial_id"] for row in schedule["test_schedule"]},
            )
            self.assertNotIn("mapping", output.read_text(encoding="utf-8"))
            self.assertNotIn("meaning", output.read_text(encoding="utf-8"))
            actual_by_id = {row["trial_id"]: row["signal"] for row in manifest["signals"]}
            expected_by_id = {
                row["trial_id"]: list(nx_blind_01.build_signal(mapping, row["meaning"], row["order"]))
                for row in schedule["test_schedule"]
            }
            self.assertEqual(actual_by_id, expected_by_id)

    def test_rejects_world_readable_sender_schedule(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            _, schedule_path, mapping_path = self._inputs(root)
            schedule_path.chmod(0o644)
            with self.assertRaisesRegex(PermissionError, "group/world accessible"):
                export_expected_signals.export_expected_signals(
                    schedule_path, mapping_path, root / "expected.json", "demo-run"
                )

    def test_rejects_world_readable_output_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            _, schedule_path, mapping_path = self._inputs(root)
            public_dir = root / "public"
            public_dir.mkdir(mode=0o755)
            with self.assertRaisesRegex(PermissionError, "group/world accessible"):
                export_expected_signals.export_expected_signals(
                    schedule_path, mapping_path, public_dir / "expected.json", "demo-run"
                )


if __name__ == "__main__":
    unittest.main()
