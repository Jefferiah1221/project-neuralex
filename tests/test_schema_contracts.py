"""JSON Schema contract tests for NEURALEX's published interfaces."""
from __future__ import annotations

import copy
import json
import pathlib
import sys
import unittest

from jsonschema import Draft202012Validator, FormatChecker

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import nx_ai_lab


class TestSchemaContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receiver_schema = json.loads(
            (ROOT / "schemas" / "receiver-packet.schema.json").read_text(encoding="utf-8")
        )
        cls.rosetta_schema = json.loads(
            (ROOT / "schemas" / "rosetta-entry.schema.json").read_text(encoding="utf-8")
        )
        cls.rosetta_example = json.loads(
            (ROOT / "examples" / "rosetta-entry.synthetic.json").read_text(encoding="utf-8")
        )
        Draft202012Validator.check_schema(cls.receiver_schema)
        Draft202012Validator.check_schema(cls.rosetta_schema)
        cls.receiver_validator = Draft202012Validator(cls.receiver_schema, format_checker=FormatChecker())
        cls.rosetta_validator = Draft202012Validator(cls.rosetta_schema, format_checker=FormatChecker())

    def test_both_schemas_are_valid_draft_2020_12(self):
        self.assertEqual(self.receiver_schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        self.assertEqual(self.rosetta_schema["$schema"], "https://json-schema.org/draft/2020-12/schema")

    def test_generated_receiver_packet_matches_schema_and_runtime_contract(self):
        _, packet, _ = nx_ai_lab._make_sender(20261212)
        self.assertEqual(list(self.receiver_validator.iter_errors(packet)), [])
        nx_ai_lab.validate_receiver_packet(packet)

    def test_receiver_schema_rejects_unknown_fields_and_bad_nested_values(self):
        _, packet, _ = nx_ai_lab._make_sender(20261213)
        unknown = copy.deepcopy(packet)
        unknown["answer_key"] = {"mapping": "leak"}
        self.assertTrue(list(self.receiver_validator.iter_errors(unknown)))
        with self.assertRaisesRegex(ValueError, "unexpected"):
            nx_ai_lab.validate_receiver_packet(unknown)

        malformed = copy.deepcopy(packet)
        malformed["training_examples"][0]["signal"] = ["one"]
        self.assertTrue(list(self.receiver_validator.iter_errors(malformed)))
        with self.assertRaises(ValueError):
            nx_ai_lab.validate_receiver_packet(malformed)

    def test_synthetic_rosetta_example_matches_schema(self):
        self.assertEqual(list(self.rosetta_validator.iter_errors(self.rosetta_example)), [])

    def test_rosetta_schema_rejects_unknown_fields_invalid_confidence_and_bad_datetime(self):
        malformed = copy.deepcopy(self.rosetta_example)
        malformed["unreviewed_claim"] = "invented"
        self.assertTrue(list(self.rosetta_validator.iter_errors(malformed)))

        malformed = copy.deepcopy(self.rosetta_example)
        malformed["interpretation"]["confidence"] = 1.5
        self.assertTrue(list(self.rosetta_validator.iter_errors(malformed)))

        malformed = copy.deepcopy(self.rosetta_example)
        malformed["provenance"]["created_at"] = "not-a-date"
        self.assertTrue(list(self.rosetta_validator.iter_errors(malformed)))


if __name__ == "__main__":
    unittest.main()
