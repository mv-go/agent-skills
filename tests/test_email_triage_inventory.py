import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/email-triage/scripts/inventory.py"
spec = importlib.util.spec_from_file_location("email_triage_inventory", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def record(*pages):
    return {"account_id": "acct", "query": "in:inbox is:unread", "pages": list(pages)}


class InventoryTests(unittest.TestCase):
    def test_complete_chain_is_deduplicated_in_order(self):
        result = module.inventory(record(
            {"page_token": None, "ids": ["a", "b"], "next_page_token": "p2"},
            {"page_token": "p2", "ids": [], "next_page_token": "p3"},
            {"page_token": "p3", "ids": ["b", "c"], "next_page_token": ""}))
        self.assertEqual((result["ids"], result["count"], result["page_count"]), (["a", "b", "c"], 3, 3))
        self.assertTrue(result["complete"])

    def test_empty_complete_selection(self):
        self.assertEqual(module.inventory(record({"page_token": None, "ids": []}))["count"], 0)

    def test_incomplete_or_broken_chains_fail(self):
        cases = {
            "incomplete": [{"page_token": None, "ids": ["a"], "next_page_token": "p2"}],
            "previous next_page_token": [{"page_token": None, "ids": ["a"], "next_page_token": "p2"},
                                         {"page_token": "other", "ids": ["b"]}],
            "repeated": [{"page_token": None, "ids": ["a"], "next_page_token": "p2"},
                         {"page_token": "p2", "ids": ["b"], "next_page_token": "p2"}],
            "invalid ID": [{"page_token": None, "ids": [""]}],
        }
        for message, pages in cases.items():
            with self.subTest(message), self.assertRaisesRegex(ValueError, message):
                module.inventory(record(*pages))
        with self.assertRaisesRegex(ValueError, "account_id"):
            module.inventory({"query": "", "pages": [{"page_token": None, "ids": []}]})

    def test_cli(self):
        ok = subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(record({"page_token": None, "ids": ["x"]})),
                            text=True, capture_output=True, check=True)
        self.assertEqual(json.loads(ok.stdout)["ids"], ["x"])
        bad = subprocess.run([sys.executable, str(SCRIPT)], input="[]", text=True, capture_output=True)
        self.assertEqual(bad.returncode, 1)


if __name__ == "__main__":
    unittest.main()
