import re
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "skills/email-triage/references/gmail-codex.md"


class GmailInventoryCodeModeTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js is required for Code Mode fixture test")
    def test_documented_inventory_function_paginates_all_fixture_pages(self):
        markdown = REFERENCE.read_text(encoding="utf-8")
        match = re.search(
            r"```js\s*(async function gmailInventory\([\s\S]*?\n\})\s*```",
            markdown,
        )
        self.assertIsNotNone(match, "named gmailInventory JavaScript snippet not found")
        function_source = match.group(1)
        fixture = r'''
const ids = Array.from({length: 250}, (_, index) => "m" + index);
const pages = [
  { message_ids: ids.slice(0, 100), next_page_token: "p2" },
  { message_ids: ids.slice(99, 199), next_page_token: "p3" },
  { message_ids: ids.slice(199), next_page_token: null },
];
const calls = [];
const searchPage = async (args) => {
  calls.push(args);
  const page = pages.shift();
  if (!page) throw new Error("unexpected extra page request");
  return page;
};
(async () => {
  const result = await gmailInventory({ searchPage, linkId: "fixture-account", query: "in:inbox", pageSize: 100 });
  if (JSON.stringify(result.messageIds) !== JSON.stringify(ids)) throw new Error("IDs not fully collected and deduplicated");
  if (result.count !== 250 || result.pageCount !== 3 || calls.length !== 3) throw new Error("incorrect inventory counts");
  if (calls[1].next_page_token !== "p2" || calls[2].next_page_token !== "p3") throw new Error("page token not forwarded");
  if (calls.some(call => call.link_id !== "fixture-account" || call.query !== "in:inbox")) throw new Error("scope/account not bound on each page");
  if (!Object.isFrozen(result) || !Object.isFrozen(result.messageIds)) throw new Error("inventory must be immutable");
})().catch(error => { console.error(error); process.exitCode = 1; });
'''
        run = subprocess.run(
            [shutil.which("node"), "-e", function_source + "\n" + fixture],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(run.returncode, 0, run.stderr or run.stdout)

    @unittest.skipUnless(shutil.which("node"), "Node.js is required for Code Mode fixture test")
    def test_documented_inventory_rejects_repeated_token(self):
        markdown = REFERENCE.read_text(encoding="utf-8")
        match = re.search(r"```js\s*(async function gmailInventory\([\s\S]*?\n\})\s*```", markdown)
        self.assertIsNotNone(match)
        fixture = r'''
let index = 0;
const searchPage = async () => (++index === 1
  ? { message_ids: ["m1"], next_page_token: "loop" }
  : { message_ids: ["m2"], next_page_token: "loop" });
(async () => {
  let rejected = false;
  try { await gmailInventory({ searchPage, linkId: "fixture-account", query: "" }); }
  catch (error) { rejected = /repeated a page token/.test(error.message); }
  if (!rejected) throw new Error("repeated token was not rejected");
})().catch(error => { console.error(error); process.exitCode = 1; });
'''
        run = subprocess.run(
            [shutil.which("node"), "-e", match.group(1) + "\n" + fixture],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(run.returncode, 0, run.stderr or run.stdout)


if __name__ == "__main__":
    unittest.main()
