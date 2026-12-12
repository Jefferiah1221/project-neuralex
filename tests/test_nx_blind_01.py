"""Offline tests for NX-BLIND-01 split construction, order balance, and scoring."""
import hashlib
import math
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import nx_blind_01 as nx  # noqa: E402


class TestSplitConstruction(unittest.TestCase):
    def test_exactly_72_qualifying_splits(self):
        splits = nx.enumerate_valid_splits()
        self.assertEqual(len(splits), 72)
        self.assertEqual(splits, tuple(sorted(splits)))

    def test_count_matches_independent_hamiltonian_cycle_formula(self):
        # Number of undirected Hamiltonian cycles in K(4,4): (4! * 4!) / (2 * 4).
        expected_cycles = (math.factorial(4) * math.factorial(4)) // 8
        self.assertEqual(expected_cycles, 72)
        self.assertEqual(len(nx.enumerate_valid_splits()), expected_cycles)

    def test_every_qualifying_split_has_valid_training_and_holdout(self):
        for split in nx.enumerate_valid_splits():
            self.assertTrue(nx.validate_training_split(split))
            self.assertEqual(len(set(split)), 8)

    def test_rejects_invalid_splits(self):
        self.assertFalse(nx.validate_training_split(range(7)))
        self.assertFalse(nx.validate_training_split([0] * 8))
        self.assertFalse(nx.validate_training_split(range(8)))

    def test_seeded_selection_is_reproducible_and_in_range(self):
        first = nx.select_split("public-test-seed")
        second = nx.select_split("public-test-seed")
        self.assertEqual(first, second)
        self.assertGreaterEqual(first["selection_index_zero_based"], 0)
        self.assertLess(first["selection_index_zero_based"], 72)
        self.assertEqual(len(first["training_meanings"]), 8)
        self.assertEqual(len(first["held_out_meanings"]), 8)
        self.assertFalse(set(first["training_meanings"]) & set(first["held_out_meanings"]))

    def test_selection_matches_independent_sha256_index_calculation(self):
        seed = "public-test-seed"
        digest = hashlib.sha256(f"NX-BLIND-01|split|{seed}".encode("utf-8")).digest()
        expected_index = int.from_bytes(digest, "big") % 72
        selected = nx.select_split(seed)
        self.assertEqual(selected["selection_index_zero_based"], expected_index)
        self.assertEqual(selected["training_indices"], nx.enumerate_valid_splits()[expected_index])

    def test_empty_seed_is_rejected(self):
        with self.assertRaises(ValueError):
            nx.select_split("")

    def test_phase_schedules_cover_split_without_overlap(self):
        result = nx.create_phase_schedules("split-seed", "order-seed")
        training = result["training_schedule"]
        test = result["test_schedule"]
        self.assertEqual(len(training), 32)
        self.assertEqual(len(test), 32)
        self.assertEqual(len({item["trial_id"] for item in training}), 32)
        self.assertEqual(len({item["trial_id"] for item in test}), 32)
        self.assertTrue(all(item["phase"] == "training" for item in training))
        self.assertTrue(all(item["phase"] == "test" for item in test))
        self.assertTrue(all(item["trial_id"].startswith("TRN-") for item in training))
        self.assertTrue(all(item["trial_id"].startswith("TST-") for item in test))
        training_ids = {item["meaning_index"] for item in training}
        test_ids = {item["meaning_index"] for item in test}
        self.assertEqual(training_ids & test_ids, set())
        self.assertEqual(training_ids | test_ids, set(range(16)))


class TestOrderSchedule(unittest.TestCase):
    def test_each_meaning_has_two_of_each_order(self):
        schedule = nx.make_order_schedule("order-seed")
        self.assertEqual(len(schedule), 64)
        for meaning_index in range(16):
            orders = [
                item["order"] for item in schedule
                if item["meaning_index"] == meaning_index
            ]
            self.assertEqual(orders.count("AB"), 2)
            self.assertEqual(orders.count("BA"), 2)

    def test_order_schedule_is_reproducible(self):
        self.assertEqual(
            nx.make_order_schedule("order-seed"),
            nx.make_order_schedule("order-seed"),
        )

    def test_phase_schedule_contains_only_selected_meanings(self):
        schedule = nx.make_order_schedule("training-seed", meaning_indices=(0, 2, 4, 6))
        self.assertEqual(len(schedule), 16)
        self.assertEqual({item["meaning_index"] for item in schedule}, {0, 2, 4, 6})

    def test_rejects_duplicate_meaning_indices(self):
        with self.assertRaises(ValueError):
            nx.make_order_schedule("seed", meaning_indices=(1, 1))


class TestSignalConstruction(unittest.TestCase):
    def test_builds_both_token_orders(self):
        mapping = {
            "◇": "A1", "○": "A2", "△": "A3", "□": "A4",
            "☆": "B1", "⬡": "B2", "⊙": "B3", "✚": "B4",
        }
        self.assertEqual(nx.build_signal(mapping, (0, 0), "AB"), ("◇", "☆"))
        self.assertEqual(nx.build_signal(mapping, (0, 0), "BA"), ("☆", "◇"))

    def test_rejects_invalid_order(self):
        mapping = {
            "◇": "A1", "○": "A2", "△": "A3", "□": "A4",
            "☆": "B1", "⬡": "B2", "⊙": "B3", "✚": "B4",
        }
        with self.assertRaises(ValueError):
            nx.build_signal(mapping, (0, 0), "AA")

    def test_rejects_incomplete_mapping(self):
        with self.assertRaises(ValueError):
            nx.build_signal({"Q7": "A1", "C8": "B1"}, (0, 0), "AB")


class TestScoring(unittest.TestCase):
    def test_unique_plurality_is_scored_correctly(self):
        expected = (0, 1)
        predictions = {
            expected: [(0, 1), (0, 1), (0, 2), (0, 1)]
        }
        result = nx.score_held_out([expected], predictions)[0]
        self.assertEqual(result["plurality_prediction"], expected)
        self.assertTrue(result["plurality_correct"])
        self.assertEqual(result["presentation_correct_count"], 3)

    def test_plurality_tie_is_incorrect(self):
        expected = (0, 1)
        predictions = {
            expected: [(0, 1), (0, 1), (1, 0), (1, 0)]
        }
        result = nx.score_held_out([expected], predictions)[0]
        self.assertIsNone(result["plurality_prediction"])
        self.assertTrue(result["plurality_tie"])
        self.assertFalse(result["plurality_correct"])

    def test_requires_four_predictions(self):
        with self.assertRaises(ValueError):
            nx.plurality_result([(0, 1), (0, 1), (0, 1)])

    def test_rejects_malformed_prediction_pair(self):
        with self.assertRaises(ValueError):
            nx.plurality_result([(0, 1), (0, 1), (0, 1), (9, 1)])

    def test_synthetic_oracle_pipeline_only_checks_plumbing(self):
        split = nx.select_split("synthetic-only-split")
        schedule = nx.make_order_schedule(
            "synthetic-only-order", split["held_out_indices"]
        )
        mapping = {
            "◇": "A1", "○": "A2", "△": "A3", "□": "A4",
            "☆": "B1", "⬡": "B2", "⊙": "B3", "✚": "B4",
        }
        predictions = {meaning: [] for meaning in split["held_out_meanings"]}
        for row in schedule:
            signal = nx.build_signal(mapping, row["meaning"], row["order"])
            decoded_values = [mapping[token] for token in signal]
            if row["order"] == "AB":
                a_value, b_value = decoded_values
            else:
                b_value, a_value = decoded_values
            predicted = (int(a_value[1:]) - 1, int(b_value[1:]) - 1)
            predictions[row["meaning"]].append(predicted)
        scored = nx.score_held_out(split["held_out_meanings"], predictions)
        self.assertEqual(sum(row["presentation_correct_count"] for row in scored), 32)
        self.assertEqual(sum(row["plurality_correct"] for row in scored), 8)
        # The test uses the private mapping as an oracle and is not experimental evidence.

    def test_missing_held_out_predictions_is_rejected(self):
        with self.assertRaises(ValueError):
            nx.score_held_out([(0, 1)], {})


if __name__ == "__main__":
    unittest.main()
