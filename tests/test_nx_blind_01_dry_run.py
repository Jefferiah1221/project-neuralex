"""Offline integration test for the synthetic NX-BLIND-01 rehearsal."""
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import nx_blind_01_dry_run  # noqa: E402


class TestSyntheticDryRun(unittest.TestCase):
    def test_full_synthetic_pipeline(self):
        with tempfile.TemporaryDirectory() as directory:
            result = nx_blind_01_dry_run.run_dry_run(directory)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["valid_split_count"], 72)
        self.assertEqual(result["training_presentations"], 32)
        self.assertEqual(result["test_presentations"], 32)
        self.assertEqual(result["prediction_lock_count"], 32)
        self.assertEqual(result["synthetic_oracle_plurality_score"], "8/8")
        self.assertEqual(result["external_api_calls"], 0)
        self.assertEqual(result["network_calls"], 0)
        self.assertFalse(result["mapping_revealed_in_public_manifest"])


if __name__ == "__main__":
    unittest.main()
