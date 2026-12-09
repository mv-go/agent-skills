import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "skills/email-triage/scripts"


def run(script, data, *args, check=True):
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / (script + ".py")), *map(str, args)],
        input=json.dumps(data),
        text=True,
        capture_output=True,
        check=check,
    )
    return json.loads(result.stdout if result.returncode == 0 else result.stderr)


def selection(mode="apply"):
    return {
        "mode": mode,
        "inventory": [
            {"account_id": "box-a", "ids": ["receipt"], "complete": True},
            {"account_id": "box-b", "ids": ["other"], "complete": True},
        ],
        "decisions": [{
            "account_id": "box-a", "id": "receipt", "action": "ARCHIVE",
            "rule": "baseline", "confidence": "high",
        }],
    }


class TriagePlanTests(unittest.TestCase):
    def test_dry_run_from_classification_to_journal_preview(self):
        result = run("classify", {"messages": [
            {"id": "receipt", "account_id": "box-a", "target": True, "kind": "receipt"},
            {"id": "other", "account_id": "box-b", "target": False, "kind": "job_digest"},
        ]})
        self.assertEqual(len(result["decisions"]), 1)
        decision = result["decisions"][0]
        data = selection("dry-run")
        data["decisions"][0]["action"] = decision["action"]
        preview = run("plan", data)
        self.assertFalse(preview["can_apply"])
        self.assertEqual([i["id"] for i in preview["items"]], ["receipt"])

        with tempfile.TemporaryDirectory() as directory:
            journal = Path(directory) / "mail.jsonl"
            item = {"id": "receipt", "action": decision["action"], "labels": ["INBOX", "UNREAD", "USER"],
                    "category": decision["category"], "reason": decision["reason"], "rule": "baseline"}
            result = run("journal", {"run_id": "test", "account": "box-a", "items": [item]},
                         "init", "--dry-run", "--journal", journal)
            self.assertEqual(result["items"][0]["expected_labels"], ["USER"])
            self.assertFalse(journal.exists())

    def test_account_and_inventory_boundaries(self):
        data = selection()
        data["decisions"][0]["id"] = "other"
        self.assertIn("outside frozen scope", run("plan", data, check=False)["error"])
        data = selection()
        data["inventory"][1]["complete"] = False
        self.assertIn("incomplete", run("plan", data, check=False)["error"])

    def test_pending_and_account_specific_rules(self):
        data = selection()
        data["decisions"][0]["rule"] = "special"
        rule = {"id": "special", "status": "pending", "account_id": "box-a", "action": "ARCHIVE"}
        data["rules"] = [rule]
        self.assertIn("not approved", run("plan", data, check=False)["error"])
        rule.update(status="approved", approval="synthetic decision", account_id="box-b")
        self.assertIn("account", run("plan", data, check=False)["error"])
        rule["account_id"] = "box-a"
        self.assertTrue(run("plan", data)["can_apply"])

    def test_one_time_archive_creates_no_rule_for_later_runs(self):
        data = selection()
        data["decisions"][0]["rule"] = "once"
        data["once"] = [{"account_id": "box-a", "id": "receipt", "action": "ARCHIVE"}]
        self.assertEqual(run("plan", data)["items"][0]["rule"], "once")
        data.pop("once")
        self.assertIn("one-time authorization", run("plan", data, check=False)["error"])


if __name__ == "__main__":
    unittest.main()
