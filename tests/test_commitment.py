"""Tests for the NEURALEX JSON commitment utility."""
import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "tools"))
import commitment  # noqa: E402


class TestCanonicalize(unittest.TestCase):
    def test_sorted_keys_and_compact_separators(self):
        obj = {"zebra": 1, "alpha": [2, 3], "beta": {"c": "d"}}
        self.assertEqual(
            commitment.canonicalize(obj),
            b'{"alpha":[2,3],"beta":{"c":"d"},"zebra":1}',
        )

    def test_unicode_is_preserved_as_utf8(self):
        canonical = commitment.canonicalize({"emoji": "🚀", "japanese": "日本語"})
        self.assertIn("🚀".encode("utf-8"), canonical)
        self.assertIn("日本語".encode("utf-8"), canonical)
        self.assertNotIn(b"\\u", canonical)

    def test_deterministic_digest_matches_hashlib(self):
        data = commitment.canonicalize({"key": "value", "num": 42})
        self.assertEqual(
            commitment.compute_sha256(data),
            hashlib.sha256(data).hexdigest(),
        )

    def test_empty_object_is_two_json_bytes(self):
        canonical = commitment.canonicalize({})
        self.assertEqual(canonical, b"{}")
        self.assertEqual(len(canonical), 2)
        self.assertEqual(
            commitment.compute_sha256(canonical),
            hashlib.sha256(b"{}").hexdigest(),
        )

    def test_non_finite_numbers_are_rejected(self):
        with self.assertRaises(ValueError):
            commitment.canonicalize({"not_a_number": float("nan")})


class TestMutation(unittest.TestCase):
    def test_flip_changes_only_first_byte(self):
        original = b"AB"
        mutated = commitment.flip_low_bit_first_byte(original)
        self.assertEqual(mutated[0], original[0] ^ 0x01)
        self.assertEqual(mutated[1:], original[1:])
        self.assertNotEqual(
            commitment.compute_sha256(original),
            commitment.compute_sha256(mutated),
        )

    def test_empty_input_is_unchanged(self):
        self.assertEqual(commitment.flip_low_bit_first_byte(b""), b"")


class TestCommandLine(unittest.TestCase):
    def test_reads_json_file_and_reports_digest(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "mapping.json"
            path.write_text('{"b":2,"a":1}', encoding="utf-8")
            expected = hashlib.sha256(b'{"a":1,"b":2}').hexdigest()
            result = subprocess.run(
                [sys.executable, str(REPO_ROOT / "tools" / "commitment.py"), str(path)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(expected, result.stdout)
            self.assertIn("Canonical byte length : 13", result.stdout)
            self.assertIn("Digests differ        : True", result.stdout)

    def test_missing_argument_returns_usage_error(self):
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "tools" / "commitment.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("Usage:", result.stderr)


if __name__ == "__main__":
    unittest.main()
