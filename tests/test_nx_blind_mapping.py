"""Offline tests for the private NX-BLIND-01 mapping generator."""
import hashlib
import json
import pathlib
import stat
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

    def test_private_mapping_and_public_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            mapping_path = pathlib.Path(directory) / "private" / "mapping.json"
            manifest_path = pathlib.Path(directory) / "public" / "commitment.json"
            manifest, private_path, public_path = generator.create_mapping_files(
                mapping_path, manifest_path
            )
            mapping_bytes = private_path.read_bytes()
            mapping = json.loads(mapping_bytes)
            expected_digest = hashlib.sha256(
                generator.canonicalize_mapping(mapping)
            ).hexdigest()
            saved_manifest = json.loads(public_path.read_text(encoding="utf-8"))

            self.assertEqual(manifest["mapping_sha256"], expected_digest)
            self.assertEqual(saved_manifest["mapping_sha256"], expected_digest)
            self.assertFalse(saved_manifest["mapping_revealed"])
            self.assertEqual(stat.S_IMODE(private_path.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(public_path.stat().st_mode), 0o644)
            self.assertNotIn("◇", saved_manifest)
            self.assertNotIn("A1", saved_manifest)

    def test_private_mapping_rejects_group_world_accessible_parent(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            public_dir = root / "public"
            public_dir.mkdir(mode=0o755)
            with self.assertRaisesRegex(PermissionError, "group/world accessible"):
                generator.create_mapping_files(
                    public_dir / "mapping.json",
                    root / "public-manifest.json",
                )
            self.assertFalse((public_dir / "mapping.json").exists())
            self.assertFalse((root / "public-manifest.json").exists())

    def test_existing_private_file_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            mapping_path = pathlib.Path(directory) / "mapping.json"
            manifest_path = pathlib.Path(directory) / "manifest.json"
            mapping_path.write_text("keep this", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                generator.create_mapping_files(mapping_path, manifest_path)
            self.assertEqual(mapping_path.read_text(encoding="utf-8"), "keep this")
            self.assertFalse(manifest_path.exists())

    def test_identical_paths_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "same.json"
            with self.assertRaises(ValueError):
                generator.create_mapping_files(path, path)


if __name__ == "__main__":
    unittest.main()
