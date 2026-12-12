"""Offline tests for NX-BLIND-01 split construction, order balance, and scoring."""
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

    def test_empty_seed_is_rejected(self):
        with self.assertRaises(ValueError):
            nx.select_split("")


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

    def test_missing_held_out_predictions_is_rejected(self):
        with self.assertRaises(ValueError):
            nx.score_held_out([(0, 1)], {})


if __name__ == "__main__":
    unittest.main()
