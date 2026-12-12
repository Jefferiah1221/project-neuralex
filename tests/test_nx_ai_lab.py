"""Offline tests for the first NX-AI-01 agent-lab harness."""
import json
import os
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT / "tools"))
import nx_ai_lab


class TestNXAILab(unittest.TestCase):
    def test_full_sender_receiver_lock_auditor_pipeline(self):
        with tempfile.TemporaryDirectory() as directory:
            result = nx_ai_lab.run_lab(output_dir=directory)
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(result["training_presentations"], 16)
            self.assertEqual(result["held_out_presentations"], 16)
            self.assertTrue(result["prediction_lock_verified"])
            self.assertTrue(result["decoder_comparison"]["predictions_agree"])
            self.assertTrue(result["decoder_comparison"]["comparison_performed_after_both_locks_verified"])
            self.assertEqual(
                result["decoder_comparison"]["scores"]["intersection"]["correct_presentations"], 16
            )
            self.assertNotEqual(result["receiver_isolation"]["rule"]["receiver_uid"], os.getuid())
            self.assertEqual(result["receiver_isolation"]["rule"]["network_namespace"], "created with unshare --net")
            self.assertEqual(result["receiver_isolation"]["intersection"]["decoder"], "intersection")
            self.assertEqual(result["score"]["correct_presentations"], 16)
            self.assertEqual(result["score"]["accuracy"], 1.0)
            self.assertEqual(result["external_api_calls"], 0)
            self.assertEqual(result["network_calls"], 0)
            self.assertEqual(result["live_experiments"], 0)

    def test_receiver_packet_rejects_private_or_unexpected_fields(self):
        _, packet, _ = nx_ai_lab._make_sender(17)
        packet["answer_key"] = {"secret": True}
        with self.assertRaisesRegex(ValueError, "unexpected"):
            nx_ai_lab.validate_receiver_packet(packet)

    def test_receiver_interface_has_no_mapping_argument(self):
        import inspect
        parameters = inspect.signature(nx_ai_lab.RuleBasedBaselineReceiver.predict).parameters
        self.assertEqual(list(parameters), ["self", "receiver_packet"])

    def test_no_training_receiver_abstains(self):
        _, packet, _ = nx_ai_lab._make_sender(18)
        packet["training_examples"] = []
        predictions = nx_ai_lab.RuleBasedBaselineReceiver().predict(packet)
        self.assertEqual(len(predictions), 16)
        self.assertTrue(all(row["abstained"] for row in predictions))
        self.assertTrue(all(row["prediction"] is None for row in predictions))

    def test_prediction_lock_detects_tampering(self):
        _, packet, _ = nx_ai_lab._make_sender(19)
        predictions = nx_ai_lab.RuleBasedBaselineReceiver().predict(packet)
        with tempfile.TemporaryDirectory() as directory:
            locked = pathlib.Path(directory) / "locked.json"
            receipt = pathlib.Path(directory) / "receipt.json"
            nx_ai_lab._lock_predictions(predictions, locked, receipt)
            self.assertEqual(len(nx_ai_lab._verify_lock(locked, receipt)), 16)
            locked.write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                nx_ai_lab._verify_lock(locked, receipt)

    def test_lock_is_write_once(self):
        _, packet, _ = nx_ai_lab._make_sender(20)
        predictions = nx_ai_lab.RuleBasedBaselineReceiver().predict(packet)
        with tempfile.TemporaryDirectory() as directory:
            locked = pathlib.Path(directory) / "locked.json"
            receipt = pathlib.Path(directory) / "receipt.json"
            nx_ai_lab._lock_predictions(predictions, locked, receipt)
            with self.assertRaises(FileExistsError):
                nx_ai_lab._lock_predictions(predictions, locked, receipt)

    def test_receiver_packet_contains_only_allowlisted_material(self):
        _, packet, _ = nx_ai_lab._make_sender(21)
        nx_ai_lab.validate_receiver_packet(packet)
        encoded = json.dumps(packet)
        self.assertNotIn("answer_key", encoded)
        self.assertNotIn("private_mapping", encoded)
        self.assertNotIn("sender_prompt", encoded)

    def test_shuffled_label_control_does_not_preserve_perfect_decode(self):
        _, packet, truth = nx_ai_lab._make_sender(22)
        labels = [row["label"] for row in packet["training_examples"]]
        labels = labels[1:] + labels[:1]
        for row, label in zip(packet["training_examples"], labels):
            row["label"] = label
        predictions = nx_ai_lab.RuleBasedBaselineReceiver().predict(packet)
        score = nx_ai_lab._audit_and_score(predictions, truth)
        self.assertLess(score["correct_presentations"], 16)

    def test_independent_decoders_agree_across_seeds(self):
        for seed in range(30, 40):
            _, packet, _ = nx_ai_lab._make_sender(seed)
            first = nx_ai_lab.RuleBasedBaselineReceiver().predict(packet)
            second = nx_ai_lab.ConstraintIntersectionReceiver().predict(packet)
            self.assertEqual(
                nx_ai_lab.canonical_bytes(first),
                nx_ai_lab.canonical_bytes(second),
                msg=f"decoder disagreement for seed {seed}",
            )

    def test_constraint_intersection_abstains_without_training(self):
        _, packet, _ = nx_ai_lab._make_sender(41)
        packet["training_examples"] = []
        predictions = nx_ai_lab.ConstraintIntersectionReceiver().predict(packet)
        self.assertTrue(all(row["abstained"] for row in predictions))

    def test_constraint_intersection_rejects_shuffled_labels_as_perfect_solution(self):
        _, packet, truth = nx_ai_lab._make_sender(42)
        labels = [row["label"] for row in packet["training_examples"]]
        labels = labels[1:] + labels[:1]
        for row, label in zip(packet["training_examples"], labels):
            row["label"] = label
        predictions = nx_ai_lab.ConstraintIntersectionReceiver().predict(packet)
        score = nx_ai_lab._audit_and_score(predictions, truth)
        self.assertLess(score["correct_presentations"], 16)

    def test_receiver_runs_unprivileged_and_cannot_read_private_sentinel(self):
        from nx_ai_isolation import run_isolated_receiver
        with tempfile.TemporaryDirectory() as directory:
            os.chmod(directory, 0o700)
            sentinel = pathlib.Path(directory) / "sender-secret.txt"
            sentinel.write_text("private mapping must not be readable", encoding="utf-8")
            os.chmod(sentinel, 0o600)
            _, packet, _ = nx_ai_lab._make_sender(24)
            predictions, metadata = run_isolated_receiver(packet, str(sentinel))
            self.assertEqual(len(predictions), 16)
            self.assertNotEqual(metadata["receiver_uid"], os.getuid())
            self.assertEqual(metadata["private_path_probe"], "blocked")
            self.assertEqual(metadata["network_namespace"], "created with unshare --net")

    def test_seed_reproducibility(self):
        mapping_a, packet_a, truth_a = nx_ai_lab._make_sender(23)
        mapping_b, packet_b, truth_b = nx_ai_lab._make_sender(23)
        self.assertEqual(mapping_a, mapping_b)
        self.assertEqual(packet_a, packet_b)
        self.assertEqual(truth_a, truth_b)


if __name__ == "__main__":
    unittest.main()
