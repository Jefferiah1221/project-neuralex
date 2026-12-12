"""
Tests for the commitment verification utility (tools.commitment).
"""

import hashlib
import json
import os
import sys
import unittest

# Add the tools directory so the commitment module is importable from any cwd.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))

import commitment  # noqa: E402


class TestCanonicalize(unittest.TestCase):
    """Tests for the canonicalize function."""

    def test_sorted_keys(self):
        """Keys must appear in alphabetical order after canonicalization."""
        obj = {'zebra': 1, 'alpha': 2, 'beta': 3}
        canonical = commitment.canonicalize(obj)
        # 'alpha' should come before 'beta' and 'zebra'
        keys_in_order = canonical.decode('utf-8')
        self.assertIn('"alpha"', keys_in_order)
        self.assertIn('"beta"', keys_in_order)
        self.assertIn('"zebra"', keys_in_order)
        alpha_pos = keys_in_order.index('"alpha"')
        beta_pos = keys_in_order.index('"beta"')
        zebra_pos = keys_in_order.index('"zebra"')
        self.assertLess(alpha_pos, beta_pos)
        self.assertLess(beta_pos, zebra_pos)

    def test_compact_whitespace(self):
        """No spaces around keys, colons, or value separators."""
        obj = {'a': [1, 2], 'b': {'c': 'd'}}
        canonical = commitment.canonicalize(obj)
        # Compact separators mean no spaces: '(': ',' not ': '
        self.assertNotIn(b' ": "', canonical)
        self.assertIn(b'{"a":[1,2],"b":{"c":"d"}}', canonical)

    def test_unicode_preservation(self):
        """Unicode characters must not be escaped."""
        obj = {'emoji': '🚀', 'japanese': '日本語'}
        canonical = commitment.canonicalize(obj)
        decoded = canonical.decode('utf-8')
        self.assertIn('🚀', decoded)
        self.assertIn('日本語', decoded)
        self.assertNotIn('\\u', decoded)

    def test_deterministic_digest(self):
        """Two calls on the same object must yield the same digest."""
        obj = {'key': 'value', 'num': 42, 'list': [1, 'two']}
        bytes1 = commitment.canonicalize(obj)
        bytes2 = commitment.canonicalize(obj)
        self.assertEqual(bytes1, bytes2)
        self.assertEqual(
            commitment.compute_sha256(bytes1),
            commitment.compute_sha256(bytes2),
        )

    def test_sha256_consistency(self):
        """Digest must match hashlib.sha256 for known input."""
        test_bytes = b'{"a":"b"}'
        expected = hashlib.sha256(test_bytes).hexdigest()
        self.assertEqual(commitment.compute_sha256(test_bytes), expected)

    def test_empty_object(self):
        """An empty JSON object canonicalizes to the two bytes {}."""
        obj = {}
        canonical = commitment.canonicalize(obj)
        self.assertEqual(canonical, b'{}')
        digest = commitment.compute_sha256(canonical)
        expected = hashlib.sha256(b'{}').hexdigest()
        self.assertEqual(digest, expected)

    def test_rejects_non_finite_numbers(self):
        """Non-standard JSON NaN values must not enter a commitment."""
        with self.assertRaises(ValueError):
            commitment.canonicalize({'value': float('nan')})


class TestOneByteMutation(unittest.TestCase):
    """Tests for the one-byte negative control."""

    def test_mutate_nonempty(self):
        """Flipping a bit in a non-empty byte string must change the digest."""
        original = b'Hello, world!'
        mutated = commitment.flip_low_bit_first_byte(original)
        self.assertNotEqual(original, mutated)
        self.assertNotEqual(
            commitment.compute_sha256(original),
            commitment.compute_sha256(mutated),
        )

    def test_mutate_different_byte(self):
        """Only the first byte should be mutated."""
        original = b'AB'
        mutated = commitment.flip_low_bit_first_byte(original)
        # First byte flipped (A = 0x41, B = 0x42)
        self.assertEqual(mutated[1], original[1])  # second byte unchanged

    def test_mutate_empty(self):
        """Empty input should be returned unchanged."""
        self.assertEqual(commitment.flip_low_bit_first_byte(b''), b'')

    def test_digests_differ_with_flip(self):
        """Full pipeline: canonicalize → mutate → digest must differ."""
        obj = {'test': True}
        canonical = commitment.canonicalize(obj)
        mutated = commitment.flip_low_bit_first_byte(canonical)
        self.assertNotEqual(
            commitment.compute_sha256(canonical),
            commitment.compute_sha256(mutated),
        )


if __name__ == '__main__':
    unittest.main()
