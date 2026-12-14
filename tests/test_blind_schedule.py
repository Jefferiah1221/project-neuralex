"""Synthetic checks for the operator's publish/lock/reveal boundary."""
import hashlib
import json
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import nx_blind_01 as nx  # noqa: E402


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def run_tool(*args):
    return subprocess.run(
        [sys.executable, "-B", str(TOOLS / "nx_blind_01.py"), *args],
        capture_output=True, text=True, encoding="utf-8", timeout=15,
    )


class TestBlindSchedule(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.sender = self.root / "sender"
        self.public = self.sender / "public-commitment.json"
        self.schedule = self.sender / "sender-schedule.json"
        self.mapping = self.sender / "mapping.json"

    def prepare(self, directory=None):
        result = run_tool("--split-seed", "audit-split", "--private-dir", directory or self.sender)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def verify(self):
        return run_tool("--private-dir", self.sender, "--verify", self.public)

    def test_old_two_seed_command_cannot_print_answers(self):
        # The old guide exposed every TST label before the first signal.
        result = run_tool("--split-seed", "audit-split", "--order-seed", "audit-order")
        self.assertEqual(result.stdout, "")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("audit-order", result.stderr)

    def test_only_split_and_commitment_are_public(self):
        result = self.prepare()
        public = json.loads(self.public.read_bytes())
        self.assertEqual(set(public), {"protocol", "split", "sender_sha256", "canonical_byte_length"})
        self.assertEqual(public["protocol"], "NX-BLIND-01/sender-v1")
        self.assertEqual(public["split"], json.loads(canonical(nx.select_split("audit-split"))))
        schedule = json.loads(self.schedule.read_bytes())
        mapping = json.loads(self.mapping.read_bytes())
        self.assertRegex(schedule["order_seed"], r"^[0-9a-f]{64}$")
        self.assertRegex(schedule["commitment_nonce"], r"^[0-9a-f]{64}$")
        self.assertNotEqual(schedule["order_seed"], schedule["commitment_nonce"])
        output = self.public.read_text(encoding="utf-8") + result.stdout + result.stderr
        for private in (schedule["order_seed"], schedule["commitment_nonce"], "TST-01",
                        "TRN-01", *mapping, hashlib.sha256(self.mapping.read_bytes()).hexdigest()):
            self.assertNotIn(private, output)
        self.assertEqual(stat.S_IMODE(self.sender.stat().st_mode), 0o700)
        for path in (self.mapping, self.schedule):
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def test_post_lock_replay_matches_all_rows_and_independent_digest(self):
        self.prepare()
        public = json.loads(self.public.read_bytes())
        schedule = json.loads(self.schedule.read_bytes())
        mapping = json.loads(self.mapping.read_bytes())
        payload = canonical({"protocol": public["protocol"], "mapping": mapping, "schedule": schedule})
        self.assertEqual(public["sender_sha256"], hashlib.sha256(payload).hexdigest())
        self.assertEqual(public["canonical_byte_length"], len(payload))
        replay = nx.create_phase_schedules(public["split"]["seed"], schedule["order_seed"])
        for phase in ("training_schedule", "test_schedule"):
            self.assertEqual(len(schedule[phase]), 32)
            self.assertEqual(schedule[phase], json.loads(canonical(replay[phase])))
        self.assertEqual(self.verify().returncode, 0)

    def test_same_split_gets_fresh_private_order(self):
        self.prepare()
        other = self.root / "another"
        self.prepare(other)
        first = json.loads(self.schedule.read_bytes())
        second = json.loads((other / self.schedule.name).read_bytes())
        self.assertEqual(first["split"], second["split"])
        self.assertNotEqual(first["order_seed"], second["order_seed"])
        self.assertNotEqual(first["commitment_nonce"], second["commitment_nonce"])
        self.assertNotEqual([row["meaning"] for row in first["test_schedule"]],
                            [row["meaning"] for row in second["test_schedule"]])

    def test_reject_changes_to_revealed_files_or_public_commitment(self):
        self.prepare()
        for path in (self.schedule, self.mapping, self.public):
            with self.subTest(path=path.name):
                original = path.read_bytes()
                changed = json.loads(original)
                if path == self.schedule:
                    changed["test_schedule"][0]["trial_id"] = "TST-99"
                elif path == self.mapping:
                    a, b = list(changed)[:2]
                    changed[a], changed[b] = changed[b], changed[a]
                else:
                    changed["split"]["seed"] = "another-split"
                path.write_bytes(canonical(changed))
                self.assertNotEqual(self.verify().returncode, 0)
                path.write_bytes(original)
        self.assertEqual(self.verify().returncode, 0)

    def test_reject_non_reproducible_schedule_even_with_matching_digest(self):
        self.prepare()
        saved = json.loads(self.schedule.read_bytes())
        saved["test_schedule"][0]["meaning"] = [99, 99]
        mapping = json.loads(self.mapping.read_bytes())
        self.schedule.write_bytes(canonical(saved))
        self.public.write_bytes(canonical(nx._sender_commitment(saved, mapping)))
        result = self.verify()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("replay", result.stderr)

    def test_refuse_private_files_in_a_checkout(self):
        (self.root / ".git").mkdir()
        result = run_tool("--split-seed", "audit-split", "--private-dir", self.sender)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.sender.exists())

    def test_private_command_rejects_supplied_order_seed(self):
        result = run_tool("--split-seed", "audit-split", "--private-dir", self.sender,
                          "--order-seed", "audit-order")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("audit-order", result.stdout + result.stderr)
        self.assertFalse(self.sender.exists())
        for missing in ("", " ", None):
            with self.assertRaises(ValueError):
                nx.create_phase_schedules("audit-split", missing)

    def test_existing_directory_cannot_be_reused(self):
        self.prepare()
        before = {p.name: p.read_bytes() for p in self.sender.iterdir()}
        result = run_tool("--split-seed", "audit-split", "--private-dir", self.sender)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual({p.name: p.read_bytes() for p in self.sender.iterdir()}, before)


if __name__ == "__main__":
    unittest.main()
