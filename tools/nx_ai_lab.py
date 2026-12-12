#!/usr/bin/env python3
"""Offline NX-AI-01 sender/receiver/auditor laboratory.

This module uses a deterministic rule-based baseline receiver, not an AI model.
It validates the information boundary and experiment plumbing only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import stat
import tempfile
from pathlib import Path
from typing import Any, Protocol

PROTOCOL_VERSION = "NX-AI-01-draft-0.3"
SYMBOLS = ["k9", "m2", "p7", "r4", "s8", "t3", "v6", "x1"]
A_VALUES = [f"A{i}" for i in range(1, 5)]
B_VALUES = [f"B{i}" for i in range(1, 5)]
TRAINING_EDGES = [
    ("A1", "B1"), ("A1", "B2"), ("A2", "B2"), ("A2", "B3"),
    ("A3", "B3"), ("A3", "B4"), ("A4", "B4"), ("A4", "B1"),
]
ALL_EDGES = [(a, b) for a in A_VALUES for b in B_VALUES]
HELD_OUT_EDGES = [edge for edge in ALL_EDGES if edge not in TRAINING_EDGES]


class ReceiverAdapter(Protocol):
    """Future adapters may implement this contract without changing the harness."""

    def predict(self, receiver_packet: dict[str, Any]) -> list[dict[str, Any]]:
        """Return one prediction per held-out signal; never receive private sender data."""
        ...


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _write_json(path: Path, value: Any, private: bool = False) -> None:
    payload = canonical_bytes(value) + b"\n"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    fd = os.open(path, flags, 0o600 if private else 0o644)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
    except Exception:
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        raise


def _make_sender(seed: int) -> tuple[dict[str, str], dict[str, Any], dict[str, Any]]:
    rng = random.Random(seed)
    symbols = SYMBOLS[:]
    rng.shuffle(symbols)
    mapping = dict(zip(symbols, A_VALUES + B_VALUES))
    reverse = {value: symbol for symbol, value in mapping.items()}

    def presentations(edges: list[tuple[str, str]], phase: str) -> list[dict[str, Any]]:
        rows = []
        for edge_index, (a_value, b_value) in enumerate(edges):
            for order in ("AB", "BA"):
                pair = [reverse[a_value], reverse[b_value]]
                if order == "BA":
                    pair.reverse()
                rows.append({
                    "trial_id": f"{phase}-{edge_index + 1:02d}-{order}",
                    "signal": pair,
                    **({"label": {"A": a_value, "B": b_value}} if phase == "train" else {}),
                })
        rng.shuffle(rows)
        return rows

    training = presentations(TRAINING_EDGES, "train")
    held_out = presentations(HELD_OUT_EDGES, "test")
    packet = {
        "run_id": f"NX-AI-01-SYNTHETIC-{seed}",
        "protocol_version": PROTOCOL_VERSION,
        "task": {
            "description": "Infer the two labeled attributes encoded by each unordered pair of opaque tokens.",
            "candidate_space": [{"A": a, "B": b} for a in A_VALUES for b in B_VALUES],
            "output_contract": {
                "prediction_field": "prediction",
                "confidence_scale": "0.0 to 1.0; descriptive only",
            },
        },
        "training_examples": training,
        "held_out_signals": [
            {"trial_id": row["trial_id"], "signal": row["signal"]}
            for row in held_out
        ],
    }
    private_truth = {
        "mapping": mapping,
        "held_out_labels": {
            row["trial_id"]: {
                "A": next(a for a, b in HELD_OUT_EDGES if reverse[a] in row["signal"] and reverse[b] in row["signal"]),
                "B": next(b for a, b in HELD_OUT_EDGES if reverse[a] in row["signal"] and reverse[b] in row["signal"]),
            }
            for row in held_out
        },
    }
    return mapping, packet, private_truth


def validate_receiver_packet(packet: dict[str, Any]) -> None:
    """Strict type- and allowlist validation for the receiver input contract."""
    required = {"run_id", "protocol_version", "task", "training_examples", "held_out_signals"}
    if not isinstance(packet, dict) or set(packet) != required:
        raise ValueError("receiver packet has missing or unexpected top-level fields")
    for field in ("run_id", "protocol_version"):
        if not isinstance(packet[field], str) or not packet[field]:
            raise ValueError(f"{field} must be a non-empty string")

    task = packet["task"]
    if not isinstance(task, dict) or set(task) != {"description", "candidate_space", "output_contract"}:
        raise ValueError("receiver task has missing or unexpected fields")
    if not isinstance(task["description"], str) or not task["description"]:
        raise ValueError("task description must be a non-empty string")
    candidate_space = task["candidate_space"]
    if not isinstance(candidate_space, list) or not candidate_space:
        raise ValueError("candidate_space must be a non-empty list")
    candidates: set[tuple[str, str]] = set()
    for candidate in candidate_space:
        if not isinstance(candidate, dict) or set(candidate) != {"A", "B"}:
            raise ValueError("candidate_space entries must contain exactly A and B")
        if not all(isinstance(candidate[axis], str) and candidate[axis] for axis in ("A", "B")):
            raise ValueError("candidate values must be non-empty strings")
        pair = (candidate["A"], candidate["B"])
        if pair in candidates:
            raise ValueError("candidate_space contains duplicate pairs")
        candidates.add(pair)
    contract = task["output_contract"]
    if not isinstance(contract, dict) or set(contract) != {"prediction_field", "confidence_scale"}:
        raise ValueError("output_contract has missing or unexpected fields")
    if not all(isinstance(value, str) and value for value in contract.values()):
        raise ValueError("output_contract values must be non-empty strings")

    training = packet["training_examples"]
    held_out = packet["held_out_signals"]
    if not isinstance(training, list) or not isinstance(held_out, list) or not held_out:
        raise ValueError("training_examples and non-empty held_out_signals must be arrays")
    seen_ids: set[str] = set()
    for row in training:
        if not isinstance(row, dict) or set(row) != {"trial_id", "signal", "label"}:
            raise ValueError("invalid training example fields")
        if not isinstance(row["trial_id"], str) or not row["trial_id"] or row["trial_id"] in seen_ids:
            raise ValueError("training trial IDs must be unique non-empty strings")
        seen_ids.add(row["trial_id"])
        if not isinstance(row["signal"], list) or len(row["signal"]) != 2:
            raise ValueError("training signal must contain exactly two tokens")
        if any(not isinstance(token, str) or not token for token in row["signal"]):
            raise ValueError("signal tokens must be non-empty strings")
        if row["signal"][0] == row["signal"][1]:
            raise ValueError("signal pair must contain distinct tokens")
        label = row["label"]
        if not isinstance(label, dict) or set(label) != {"A", "B"}:
            raise ValueError("training label must contain exactly A and B")
        if not all(isinstance(label[axis], str) and label[axis] for axis in ("A", "B")):
            raise ValueError("training label values must be non-empty strings")
        if not any(label["A"] == a and label["B"] == b for a, b in candidates):
            raise ValueError("training label is outside the declared candidate space")

    for row in held_out:
        if not isinstance(row, dict) or set(row) != {"trial_id", "signal"}:
            raise ValueError("invalid held-out signal fields")
        if not isinstance(row["trial_id"], str) or not row["trial_id"] or row["trial_id"] in seen_ids:
            raise ValueError("held-out trial IDs must be unique and distinct from training IDs")
        seen_ids.add(row["trial_id"])
        if not isinstance(row["signal"], list) or len(row["signal"]) != 2:
            raise ValueError("held-out signal must contain exactly two tokens")
        if any(not isinstance(token, str) or not token for token in row["signal"]):
            raise ValueError("held-out signal tokens must be non-empty strings")
        if row["signal"][0] == row["signal"][1]:
            raise ValueError("held-out signal pair must contain distinct tokens")


def validate_predictions(
    predictions: list[dict[str, Any]], receiver_packet: dict[str, Any]
) -> None:
    """Validate receiver output values and exact held-out trial coverage."""
    import math

    if not isinstance(predictions, list):
        raise ValueError("receiver predictions must be a list")
    held_out = receiver_packet["held_out_signals"]
    expected_ids = {row["trial_id"] for row in held_out}
    actual_ids: set[str] = set()
    allowed_pairs = {
        (candidate["A"], candidate["B"])
        for candidate in receiver_packet["task"]["candidate_space"]
    }
    if len(predictions) != len(expected_ids):
        raise ValueError("receiver prediction count does not match held-out count")
    for row in predictions:
        if not isinstance(row, dict) or set(row) != {"trial_id", "prediction", "confidence", "abstained"}:
            raise ValueError("receiver prediction has missing or unexpected fields")
        trial_id = row["trial_id"]
        if not isinstance(trial_id, str) or trial_id not in expected_ids or trial_id in actual_ids:
            raise ValueError("receiver prediction IDs must exactly cover held-out trials once")
        actual_ids.add(trial_id)
        confidence = row["confidence"]
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
            raise ValueError("prediction confidence must be numeric")
        if not math.isfinite(confidence) or not 0.0 <= confidence <= 1.0:
            raise ValueError("prediction confidence must be finite and between 0 and 1")
        if not isinstance(row["abstained"], bool):
            raise ValueError("abstained must be boolean")
        prediction = row["prediction"]
        if row["abstained"]:
            if prediction is not None:
                raise ValueError("abstaining prediction must have a null prediction")
        else:
            if not isinstance(prediction, dict) or set(prediction) != {"A", "B"}:
                raise ValueError("non-abstaining prediction must contain exactly A and B")
            if (
                not isinstance(prediction["A"], str)
                or not isinstance(prediction["B"], str)
                or (prediction["A"], prediction["B"]) not in allowed_pairs
            ):
                raise ValueError("prediction is outside the declared candidate space")
    if actual_ids != expected_ids:
        raise ValueError("receiver predictions do not cover the held-out trials")


class RuleBasedBaselineReceiver:
    """Learns token-to-attribute associations from repeated labeled training edges.

    This is an interpretable algorithmic baseline, not an AI model. It receives only
    the receiver packet. No mapping or answer-key argument exists in this interface.
    """

    def predict(self, receiver_packet: dict[str, Any]) -> list[dict[str, Any]]:
        validate_receiver_packet(receiver_packet)
        observations: dict[str, list[dict[str, str]]] = {}
        for row in receiver_packet["training_examples"]:
            for token in row["signal"]:
                observations.setdefault(token, []).append(row["label"])

        token_meaning: dict[str, tuple[str, str]] = {}
        for token, labels in observations.items():
            for axis in ("A", "B"):
                values = {label[axis] for label in labels}
                if len(values) == 1:
                    token_meaning[token] = (axis, next(iter(values)))
                    break

        predictions = []
        for row in receiver_packet["held_out_signals"]:
            decoded: dict[str, str] = {}
            for token in row["signal"]:
                if token in token_meaning:
                    axis, value = token_meaning[token]
                    decoded[axis] = value
            complete = set(decoded) == {"A", "B"}
            predictions.append({
                "trial_id": row["trial_id"],
                "prediction": decoded if complete else None,
                "confidence": 1.0 if complete else 0.0,
                "abstained": not complete,
            })
        return predictions


class ConstraintIntersectionReceiver:
    """Independent decoder using per-occurrence constraint intersection.

    For each token, each labeled training edge permits either endpoint role.
    Intersecting those candidate (axis, value) pairs across occurrences leaves
    the token's unique role/value when the training design identifies it.
    This uses a different inference procedure from RuleBasedBaselineReceiver.
    """

    def predict(self, receiver_packet: dict[str, Any]) -> list[dict[str, Any]]:
        validate_receiver_packet(receiver_packet)
        candidates: dict[str, set[tuple[str, str]]] = {}
        for row in receiver_packet["training_examples"]:
            permitted = {
                ("A", row["label"]["A"]),
                ("B", row["label"]["B"]),
            }
            for token in row["signal"]:
                if token in candidates:
                    candidates[token].intersection_update(permitted)
                else:
                    candidates[token] = set(permitted)

        token_meaning = {
            token: next(iter(options))
            for token, options in candidates.items()
            if len(options) == 1
        }
        predictions = []
        for row in receiver_packet["held_out_signals"]:
            decoded: dict[str, str] = {}
            for token in row["signal"]:
                meaning = token_meaning.get(token)
                if meaning is not None:
                    axis, value = meaning
                    decoded[axis] = value
            complete = set(decoded) == {"A", "B"}
            predictions.append({
                "trial_id": row["trial_id"],
                "prediction": decoded if complete else None,
                "confidence": 1.0 if complete else 0.0,
                "abstained": not complete,
            })
        return predictions


def _lock_predictions(predictions: list[dict[str, Any]], path: Path, receipt_path: Path) -> dict[str, Any]:
    if not predictions:
        raise ValueError("cannot lock an empty prediction set")
    ids = [row.get("trial_id") for row in predictions]
    if len(ids) != len(set(ids)) or any(not isinstance(item, str) for item in ids):
        raise ValueError("prediction trial IDs must be unique strings")
    payload = canonical_bytes({"predictions": predictions}) + b"\n"
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())
    receipt = {
        "protocol_version": PROTOCOL_VERSION,
        "prediction_count": len(predictions),
        "predictions_sha256": sha256_bytes(payload),
        "lock_status": "locked-before-reveal",
    }
    _write_json(receipt_path, receipt, private=True)
    return receipt


def _verify_lock(path: Path, receipt_path: Path) -> list[dict[str, Any]]:
    payload = path.read_bytes()
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    if sha256_bytes(payload) != receipt["predictions_sha256"]:
        raise ValueError("prediction lock hash mismatch")
    predictions = json.loads(payload.decode("utf-8"))["predictions"]
    if len(predictions) != receipt["prediction_count"]:
        raise ValueError("prediction lock count mismatch")
    if receipt["lock_status"] != "locked-before-reveal":
        raise ValueError("prediction lock was not marked pre-reveal")
    return predictions


def _audit_and_score(
    predictions: list[dict[str, Any]], private_truth: dict[str, Any]
) -> dict[str, Any]:
    truth = private_truth["held_out_labels"]
    if {row["trial_id"] for row in predictions} != set(truth):
        raise ValueError("prediction IDs do not match held-out answer-key IDs")
    scored = []
    for row in predictions:
        expected = truth[row["trial_id"]]
        correct = row["prediction"] == expected
        scored.append({"trial_id": row["trial_id"], "correct": correct, "abstained": row["abstained"]})
    return {
        "held_out_presentations": len(scored),
        "correct_presentations": sum(item["correct"] for item in scored),
        "accuracy": sum(item["correct"] for item in scored) / len(scored),
        "abstentions": sum(item["abstained"] for item in scored),
        "classification": "synthetic algorithmic baseline result; not an AI-agent result",
    }


def run_lab(seed: int = 20261212, output_dir: str | Path | None = None) -> dict[str, Any]:
    """Run the full synthetic sender -> blind baseline receiver -> lock -> auditor flow."""
    temporary = tempfile.TemporaryDirectory() if output_dir is None else None
    root = Path(temporary.name if temporary else output_dir)
    root.mkdir(parents=True, exist_ok=True)
    os.chmod(root, 0o700)
    try:
        mapping, packet, private_truth = _make_sender(seed)
        validate_receiver_packet(packet)
        mapping_path = root / "sender-private-mapping.json"
        truth_path = root / "sender-private-answer-key.json"
        packet_path = root / "receiver-packet.json"
        prediction_paths = {
            "rule": (root / "locked-predictions-rule.json", root / "prediction-lock-rule.json"),
            "intersection": (root / "locked-predictions-intersection.json", root / "prediction-lock-intersection.json"),
        }
        _write_json(mapping_path, mapping, private=True)
        _write_json(truth_path, private_truth, private=True)
        _write_json(packet_path, packet, private=True)

        # Run two algorithmically distinct decoders in separate isolated processes.
        from nx_ai_isolation import run_isolated_receiver
        locked_by_decoder: dict[str, list[dict[str, Any]]] = {}
        receipts: dict[str, dict[str, Any]] = {}
        isolation_by_decoder: dict[str, dict[str, Any]] = {}
        for decoder_name in ("rule", "intersection"):
            predictions, isolation = run_isolated_receiver(packet, algorithm=decoder_name)
            prediction_path, receipt_path = prediction_paths[decoder_name]
            receipts[decoder_name] = _lock_predictions(predictions, prediction_path, receipt_path)
            isolation_by_decoder[decoder_name] = isolation
            locked_by_decoder[decoder_name] = _verify_lock(prediction_path, receipt_path)

        # Compare only after both independent prediction locks verify.
        decoders_agree = (
            canonical_bytes(locked_by_decoder["rule"])
            == canonical_bytes(locked_by_decoder["intersection"])
        )
        if not decoders_agree:
            raise AssertionError("independent baseline decoders disagree; refusing a single merged score")

        # The auditor opens private truth only after both immutable locks exist and verify.
        revealed_truth = json.loads(truth_path.read_text(encoding="utf-8"))
        scores = {
            name: _audit_and_score(predictions, revealed_truth)
            for name, predictions in locked_by_decoder.items()
        }
        private_modes = {
            path.name: stat.S_IMODE(path.stat().st_mode)
            for path in (
                mapping_path, truth_path, packet_path,
                *(item for pair in prediction_paths.values() for item in pair),
            )
        }
        if any(mode != 0o600 for mode in private_modes.values()):
            raise AssertionError("private artifacts must have mode 0600")
        if "mapping" in packet or "answer_key" in packet or "sender_private" in packet:
            raise AssertionError("receiver packet contains a forbidden private field")
        result = {
            "status": "PASS",
            "run_id": packet["run_id"],
            "protocol_version": PROTOCOL_VERSION,
            "classification": "offline synthetic plumbing and algorithmic baseline only; not a live AI experiment",
            "roles": {
                "sender": "synthetic fixture generator",
                "receiver": "rule-based baseline; no model API",
                "auditor": "post-lock integrity and scoring function",
            },
            "training_presentations": len(packet["training_examples"]),
            "held_out_presentations": len(packet["held_out_signals"]),
            "prediction_lock_verified": True,
            "prediction_lock_sha256": {
                name: receipt["predictions_sha256"] for name, receipt in receipts.items()
            },
            "receiver_isolation": isolation_by_decoder,
            "decoder_comparison": {
                "decoders": ["rule", "intersection"],
                "predictions_agree": decoders_agree,
                "comparison_performed_after_both_locks_verified": True,
                "scores": scores,
            },
            "private_artifact_modes": private_modes,
            "score": scores["rule"],
            "external_api_calls": 0,
            "network_calls": 0,
            "live_experiments": 0,
            "limitations": [
                "The baseline is a deterministic algorithm, not an AI model.",
                "The receiver runs in a Docker container with a read-only root, no network, separate input/output mounts, and bounded resources; it still shares the host kernel and trusted Docker daemon.",
                "The synthetic signal convention was designed by the test fixture, not discovered in deployed AI systems.",
            ],
        }
        return result
    finally:
        if temporary is not None:
            temporary.cleanup()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=20261212)
    parser.add_argument("--output-dir", help="optional private artifact directory; defaults to auto-cleaned temp storage")
    args = parser.parse_args()
    print(json.dumps(run_lab(args.seed, args.output_dir), indent=2))


if __name__ == "__main__":
    main()
