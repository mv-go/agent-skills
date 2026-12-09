import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/email-triage/scripts/journal.py"
spec = importlib.util.spec_from_file_location("journal", SCRIPT)
journal = importlib.util.module_from_spec(spec)
spec.loader.exec_module(journal)


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, "journal.jsonl")
        self.plan = {"run_id": "run1", "account": "a", "items": [
            {"id": "1", "labels": ["INBOX", "UNREAD", "Label_1"], "action": "ARCHIVE", "category": "receipt", "reason": "completed", "rule": "archive"},
            {"id": "2", "labels": ["INBOX", "UNREAD"], "action": "DELETE", "category": "noise", "reason": "advertising", "rule": "delete"}]}

    def call(self, command, items, account="a", **kwargs):
        return journal.process(command, {"run_id": "run1", "account": account, "items": items}, self.path, **kwargs)

    def test_dry_run_and_idempotent_init(self):
        preview = journal.process("init", self.plan, self.path, True)
        self.assertEqual(preview["items"][0]["expected_labels"], ["Label_1"])
        self.assertFalse(os.path.exists(self.path))
        journal.process("init", self.plan, self.path)
        self.assertEqual(os.stat(self.path).st_mode & 0o777, 0o600)
        before = Path(self.path).read_bytes()
        self.assertEqual(journal.process("init", self.plan, self.path)["status"], "already_initialized")
        self.assertEqual(Path(self.path).read_bytes(), before)

    def test_partial_verification_and_safe_rollback(self):
        journal.process("init", self.plan, self.path)
        checked = self.call("verify", [{"id": "1", "labels": ["Label_1", "NEW"]}, {"id": "2", "labels": ["INBOX", "UNREAD"]}])
        self.assertEqual([x["status"] for x in checked["items"]], ["verified", "mismatch"])
        result = self.call("rollback", [{"id": "1", "labels": ["Label_1", "NEW"]}, {"id": "2", "labels": ["TRASH", "UNREAD"]}])["items"]
        self.assertEqual(result[0]["add_labels"], ["INBOX", "UNREAD"])
        self.assertEqual(result[0]["remove_labels"], [])
        self.assertEqual(result[1]["status"], "unverified")
        self.assertEqual(self.call("rollback", [{"id": "1", "labels": ["INBOX", "Label_1"]}])["items"][0]["status"], "drift")
        self.call("verify", [{"id": "2", "labels": ["TRASH", "UNREAD"]}])
        plan = self.call("rollback", [{"id": "2", "labels": ["TRASH", "UNREAD", "USER"]}])["items"][0]
        self.assertEqual((plan["add_labels"], plan["remove_labels"]), (["INBOX"], ["TRASH"]))

    def test_recovery_readback_is_journaled_and_repeat_is_a_noop(self):
        journal.process("init", self.plan, self.path)
        self.call("verify", [{"id": "1", "labels": ["Label_1"]}])
        current = [{"id": "1", "labels": ["INBOX", "UNREAD", "Label_1", "NEW"]}]
        restored = self.call("verify-restore", current)["items"]
        self.assertEqual(restored[0]["status"], "restored")
        self.assertEqual(self.call("rollback", current)["items"][0]["status"], "original_state")
        recorded = json.loads(Path(self.path).read_text().splitlines()[-1])
        self.assertEqual(recorded["type"], "verify-restore")

    def test_trash_does_not_count_as_verified_archive(self):
        journal.process("init", self.plan, self.path)
        outcome = self.call("verify", [{"id": "1", "labels": ["TRASH", "Label_1"]}])
        self.assertEqual(outcome["items"][0]["status"], "mismatch")

    def test_failed_read_and_crash_reconciliation(self):
        journal.process("init", self.plan, self.path)
        res = self.call("verify", [{"id": "1"}, {"id": "2", "labels": None}])
        self.assertEqual([x["status"] for x in res["items"]], ["unavailable", "unavailable"])
        self.assertEqual(self.call("rollback", [{"id": "1", "labels": ["Label_1"]}])["items"][0]["status"], "unverified")
        self.call("verify", [{"id": "1", "labels": ["Label_1"]}])
        self.assertEqual(self.call("rollback", [{"id": "1", "labels": ["Label_1"]}])["items"][0]["status"], "plan")
        with open(self.path, "a") as f:
            f.write('{"type":')
        with self.assertRaisesRegex(ValueError, "incomplete"):
            self.call("verify", [{"id": "1", "labels": []}])

    def test_account_ids_permissions_and_sensitive_fields(self):
        journal.process("init", self.plan, self.path)
        for data, account in [([{"id": "1", "labels": []}], "other"), ([{"id": "foreign", "labels": []}], "a"), ([{"id": "1", "labels": [], "body": "secret"}], "a")]:
            with self.assertRaises(ValueError):
                self.call("verify", data, account)
        os.chmod(self.path, 0o644)
        with self.assertRaisesRegex(ValueError, "permissions"):
            self.call("verify", [{"id": "1", "labels": []}])

    def test_cli_dry_run(self):
        result = subprocess.run([sys.executable, str(SCRIPT), "init", "--journal", self.path, "--dry-run"], input=json.dumps(self.plan), text=True, capture_output=True, check=True)
        self.assertTrue(json.loads(result.stdout)["dry_run"])
        self.assertFalse(os.path.exists(self.path))


if __name__ == "__main__":
    unittest.main()
