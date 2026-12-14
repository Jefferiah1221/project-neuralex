"""Offline tests for the private NX-BLIND-01 mapping generator."""
import hashlib
import json
import pathlib
import stat
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import generate_nx_blind_mapping as generator  # noqa: E402


class TestMappingGeneration(unittest.TestCase):
    def test_mapping_is_a_bijection(self):
        mapping = generator.generate_mapping()
        self.assertEqual(set(mapping), set(generator.SYMBOLS))
        self.assertEqual(set(mapping.values()), set(generator.VALUES))
        self.assertEqual(len(mapping), 8)

    def test_private_mapping_and_private_digest(self):
        with tempfile.TemporaryDirectory() as directory:
            mapping_path = pathlib.Path(directory) / "private" / "mapping.json"
            manifest_path = pathlib.Path(directory) / "private" / "commitment.json"
            manifest, private_path, digest_path = generator.create_mapping_files(
                mapping_path, manifest_path
            )
            mapping_bytes = private_path.read_bytes()
            mapping = json.loads(mapping_bytes)
            expected_digest = hashlib.sha256(
                generator.canonicalize_mapping(mapping)
            ).hexdigest()
            saved_manifest = json.loads(digest_path.read_text(encoding="utf-8"))

            self.assertEqual(manifest["mapping_sha256"], expected_digest)
            self.assertEqual(saved_manifest["mapping_sha256"], expected_digest)
            self.assertFalse(saved_manifest["mapping_revealed"])
            self.assertEqual(stat.S_IMODE(private_path.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(digest_path.stat().st_mode), 0o600)
            self.assertNotIn("◇", saved_manifest)
            self.assertNotIn("A1", saved_manifest)

    def test_existing_private_file_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            mapping_path = pathlib.Path(directory) / "mapping.json"
            manifest_path = pathlib.Path(directory) / "manifest.json"
            mapping_path.write_text("keep this", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                generator.create_mapping_files(mapping_path, manifest_path)
            self.assertEqual(mapping_path.read_text(encoding="utf-8"), "keep this")
            self.assertFalse(manifest_path.exists())

    def test_legacy_cli_does_not_print_mapping_digest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            result = subprocess.run(
                [sys.executable, "-B", generator.__file__, "--mapping-output", root / "mapping.json",
                 "--manifest-output", root / "digest.json"],
                capture_output=True, text=True, check=True, timeout=15,
            )
            digest = hashlib.sha256((root / "mapping.json").read_bytes()).hexdigest()
            self.assertNotIn(digest, result.stdout + result.stderr)
            self.assertIn("private", result.stdout.lower())

    def test_identical_paths_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "same.json"
            with self.assertRaises(ValueError):
                generator.create_mapping_files(path, path)


if __name__ == "__main__":
    unittest.main()
