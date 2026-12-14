#!/usr/bin/env python3
"""Deterministic NX-BLIND-01 split validation and descriptive scoring helpers."""
from collections import Counter
from itertools import combinations, product
import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import re
import secrets

if __package__:
    from . import generate_nx_blind_mapping as mapping_tool
else:
    import generate_nx_blind_mapping as mapping_tool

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
    """Build a sender-only schedule. Anyone with both seeds can reconstruct the answers."""
    if not isinstance(order_seed, str) or not order_seed.strip():
        raise ValueError("order seed must be a non-empty string")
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


SENDER_PROTOCOL = "NX-BLIND-01/sender-v1"


def _sender_commitment(schedule, mapping):
    """Commit to both private files together. Never expose the bare mapping digest."""
    payload = mapping_tool.canonicalize_mapping({
        "protocol": SENDER_PROTOCOL, "schedule": schedule, "mapping": mapping,
    })
    # Only this allowlist is public. The split identifies candidates, not trial labels.
    return {
        "protocol": SENDER_PROTOCOL,
        "split": schedule["split"],
        "sender_sha256": hashlib.sha256(payload).hexdigest(),
        "canonical_byte_length": len(payload),
    }


def prepare_sender(directory, split_seed):
    """Create a fresh private sender directory. Only the final manifest may be shared."""
    if os.name != "posix":
        raise OSError("sender preparation requires POSIX private file permissions")
    if any((parent / ".git").exists() for parent in directory.resolve().parents):
        raise ValueError("choose a private directory outside a Git checkout")
    order_seed = secrets.token_hex(32)
    schedule = create_phase_schedules(split_seed, order_seed)
    schedule["order_seed"] = order_seed
    schedule["commitment_nonce"] = secrets.token_hex(32)
    mapping = mapping_tool.generate_mapping()
    manifest = _sender_commitment(schedule, mapping)

    # Refuse reuse and never leave a shareable receipt for an incomplete write.
    directory.mkdir(mode=0o700)
    for name, data in (("sender-schedule.json", schedule), ("mapping.json", mapping),
                       ("public-commitment.json", manifest)):
        mapping_tool.write_exclusive(directory / name, mapping_tool.canonicalize_mapping(data), 0o600)


def verify_sender(directory, public_path):
    """After lock, reconstruct the schedule and compare with the original public bytes."""
    schedule_bytes = (directory / "sender-schedule.json").read_bytes()
    mapping_bytes = (directory / "mapping.json").read_bytes()
    saved = json.loads(schedule_bytes)
    mapping = json.loads(mapping_bytes)
    if (not isinstance(mapping, dict) or set(mapping) != set(mapping_tool.SYMBOLS)
            or set(mapping.values()) != set(mapping_tool.VALUES)
            or mapping_tool.canonicalize_mapping(mapping) != mapping_bytes):
        raise ValueError("invalid private mapping")

    for key in ("order_seed", "commitment_nonce"):
        if not re.fullmatch(r"[0-9a-f]{64}", saved[key]):
            raise ValueError("invalid private randomness")
    replay = create_phase_schedules(saved["split"]["seed"], saved["order_seed"])
    replay["order_seed"] = saved["order_seed"]
    replay["commitment_nonce"] = saved["commitment_nonce"]
    if mapping_tool.canonicalize_mapping(replay) != schedule_bytes:
        raise ValueError("private schedule does not match replay")
    expected = _sender_commitment(replay, mapping)
    if mapping_tool.canonicalize_mapping(expected) != public_path.read_bytes():
        raise ValueError("sender files do not match the original public commitment")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--private-dir", type=Path, required=True,
                        help="private sender directory outside Git (new for preparation)")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--split-seed", help="prepare a sender packet with this public split seed")
    action.add_argument("--verify", type=Path, help="after lock, check against the original public manifest")
    # Fail closed on the previous invocation without echoing its seed into logs.
    parser.add_argument("--order-seed", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.order_seed is not None:
        parser.error("order seeds are generated privately, remove --order-seed")
    try:
        if args.verify is not None:
            verify_sender(args.private_dir, args.verify)
            print("Verified the original commitment and both 32-row schedules.")
        else:
            prepare_sender(args.private_dir, args.split_seed)
            print("Share only public-commitment.json. Keep the other files private until lock.")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
