#!/usr/bin/env python3
"""Deterministic NX-BLIND-01 split validation and descriptive scoring helpers."""
from collections import Counter
from itertools import combinations, product
import argparse
import hashlib
import json
import random

ATTRIBUTE_VALUES = range(4)
EDGES = tuple(product(ATTRIBUTE_VALUES, ATTRIBUTE_VALUES))
MEANING_COUNT = len(EDGES)
TRAINING_SIZE = 8
REPEATS_PER_MEANING = 4


def _is_connected(edge_indices):
    """Check connectivity of the bipartite graph induced by edge indices."""
    adjacency = {("A", value): set() for value in ATTRIBUTE_VALUES}
    adjacency.update({("B", value): set() for value in ATTRIBUTE_VALUES})
    for index in edge_indices:
        a_value, b_value = EDGES[index]
        adjacency[("A", a_value)].add(("B", b_value))
        adjacency[("B", b_value)].add(("A", a_value))

    seen = set()
    stack = [("A", 0)]
    while stack:
        node = stack.pop()
        if node in seen:
            continue
        seen.add(node)
        stack.extend(adjacency[node] - seen)
    return len(seen) == 8


def validate_training_split(training_indices):
    """Return True only for an 8-edge split with degree two and connected halves."""
    indices = tuple(training_indices)
    if len(indices) != TRAINING_SIZE or len(set(indices)) != TRAINING_SIZE:
        return False
    if any(not isinstance(index, int) or isinstance(index, bool) or index < 0 or index >= MEANING_COUNT for index in indices):
        return False

    training = set(indices)
    held_out = set(range(MEANING_COUNT)) - training
    a_degrees = Counter(EDGES[index][0] for index in training)
    b_degrees = Counter(EDGES[index][1] for index in training)
    if any(a_degrees[value] != 2 for value in ATTRIBUTE_VALUES):
        return False
    if any(b_degrees[value] != 2 for value in ATTRIBUTE_VALUES):
        return False
    return _is_connected(training) and _is_connected(held_out)


def enumerate_valid_splits():
    """Enumerate qualifying 8-edge training subsets in lexicographic order."""
    return tuple(
        candidate
        for candidate in combinations(range(MEANING_COUNT), TRAINING_SIZE)
        if validate_training_split(candidate)
    )


def select_split(seed):
    """Select one qualifying split by the published SHA-256 modulo-72 rule."""
    if not isinstance(seed, str) or not seed:
        raise ValueError("split seed must be a non-empty string")
    candidates = enumerate_valid_splits()
    if len(candidates) != 72:
        raise RuntimeError(f"expected 72 qualifying splits, found {len(candidates)}")
    digest = hashlib.sha256(f"NX-BLIND-01|split|{seed}".encode("utf-8")).digest()
    selection_index = int.from_bytes(digest, "big", signed=False) % len(candidates)
    training_indices = candidates[selection_index]
    held_out_indices = tuple(
        index for index in range(MEANING_COUNT) if index not in set(training_indices)
    )
    return {
        "seed": seed,
        "digest_sha256": digest.hex(),
        "selection_index_zero_based": selection_index,
        "training_indices": training_indices,
        "held_out_indices": held_out_indices,
        "training_meanings": tuple(EDGES[index] for index in training_indices),
        "held_out_meanings": tuple(EDGES[index] for index in held_out_indices),
    }


def make_order_schedule(seed, meaning_indices=None):
    """Create a reproducible phase schedule with 2 AB and 2 BA presentations per meaning."""
    if not isinstance(seed, str) or not seed:
        raise ValueError("order seed must be a non-empty string")
    if meaning_indices is None:
        meaning_indices = range(MEANING_COUNT)
    selected = tuple(meaning_indices)
    if not selected or len(set(selected)) != len(selected):
        raise ValueError("meaning_indices must be a non-empty sequence without duplicates")
    if any(not isinstance(index, int) or index < 0 or index >= MEANING_COUNT for index in selected):
        raise ValueError("meaning_indices must contain only integers from 0 through 15")

    rng = random.Random(seed)
    schedule = []
    for meaning_index in selected:
        meaning = EDGES[meaning_index]
        orders = ["AB", "AB", "BA", "BA"]
        rng.shuffle(orders)
        for repeat_index, order in enumerate(orders):
            schedule.append({
                "meaning_index": meaning_index,
                "meaning": meaning,
                "repeat_index": repeat_index,
                "order": order,
            })
    rng.shuffle(schedule)
    return tuple(schedule)


def build_signal(symbol_to_value, meaning, order):
    """Build an opaque two-token signal from the private symbol-to-value mapping."""
    meaning = tuple(meaning)
    if len(meaning) != 2 or meaning[0] not in ATTRIBUTE_VALUES or meaning[1] not in ATTRIBUTE_VALUES:
        raise ValueError("meaning must be a valid (A-value, B-value) pair")
    if order not in ("AB", "BA"):
        raise ValueError("order must be AB or BA")
    expected_values = {f"A{value + 1}" for value in ATTRIBUTE_VALUES} | {
        f"B{value + 1}" for value in ATTRIBUTE_VALUES
    }
    if len(symbol_to_value) != 8 or set(symbol_to_value.values()) != expected_values:
        raise ValueError("mapping must be a bijection over all eight attribute values")
    value_to_symbol = {value: symbol for symbol, value in symbol_to_value.items()}
    a_symbol = value_to_symbol.get(f"A{meaning[0] + 1}")
    b_symbol = value_to_symbol.get(f"B{meaning[1] + 1}")
    if a_symbol is None or b_symbol is None or a_symbol == b_symbol:
        raise ValueError("mapping must contain one distinct symbol for each attribute value")
    return (a_symbol, b_symbol) if order == "AB" else (b_symbol, a_symbol)


def create_phase_schedules(split_seed, order_seed):
    """Return public split details and separately randomized training/test schedules."""
    split = select_split(split_seed)
    training_rows = make_order_schedule(
        f"{order_seed}|training", split["training_indices"]
    )
    test_rows = make_order_schedule(
        f"{order_seed}|test", split["held_out_indices"]
    )
    training_schedule = tuple(
        {**row, "phase": "training", "trial_id": f"TRN-{index:02d}"}
        for index, row in enumerate(training_rows, start=1)
    )
    test_schedule = tuple(
        {**row, "phase": "test", "trial_id": f"TST-{index:02d}"}
        for index, row in enumerate(test_rows, start=1)
    )
    return {
        "split": split,
        "training_schedule": training_schedule,
        "test_schedule": test_schedule,
    }


def _normalize_meaning_pair(meaning):
    """Validate and normalize a predicted (A-index, B-index) pair."""
    if not isinstance(meaning, (tuple, list)) or len(meaning) != 2:
        raise ValueError("each prediction must be a two-value (A-index, B-index) pair")
    a_value, b_value = meaning
    if any(
        not isinstance(value, int) or isinstance(value, bool) or value not in ATTRIBUTE_VALUES
        for value in (a_value, b_value)
    ):
        raise ValueError("predicted A and B values must each be integers from 0 through 3")
    return (a_value, b_value)


def plurality_result(predictions):
    """Return the unique plurality winner, or None when the highest count is tied."""
    if len(predictions) != REPEATS_PER_MEANING:
        raise ValueError("exactly four predictions are required per held-out meaning")
    counts = Counter(_normalize_meaning_pair(prediction) for prediction in predictions)
    highest = max(counts.values())
    winners = [prediction for prediction, count in counts.items() if count == highest]
    return winners[0] if len(winners) == 1 else None


def score_held_out(held_out_meanings, predictions_by_meaning):
    """Score fixed four-repeat predictions; ties are incorrect for the plurality endpoint."""
    rows = []
    for meaning in held_out_meanings:
        expected = _normalize_meaning_pair(meaning)
        predictions = predictions_by_meaning.get(expected)
        if predictions is None:
            raise ValueError(f"missing predictions for held-out meaning {expected}")
        if len(predictions) != REPEATS_PER_MEANING:
            raise ValueError(f"meaning {expected} must have exactly four predictions")
        normalized = [_normalize_meaning_pair(prediction) for prediction in predictions]
        presentation_correct = [prediction == expected for prediction in normalized]
        winner = plurality_result(normalized)
        rows.append({
            "meaning": expected,
            "predictions": tuple(normalized),
            "presentation_correct": tuple(presentation_correct),
            "presentation_correct_count": sum(presentation_correct),
            "plurality_prediction": winner,
            "plurality_tie": winner is None,
            "plurality_correct": winner == expected,
        })
    return tuple(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split-seed", required=True, help="public split-selection seed")
    parser.add_argument("--order-seed", required=True, help="public trial-order seed")
    args = parser.parse_args()
    result = create_phase_schedules(args.split_seed, args.order_seed)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
