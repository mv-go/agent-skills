# Gmail in Claude

**Tools.** Gmail tools may be deferred: run a tool search for `gmail` before concluding there are none. Prefixes vary (`mcp__claude_ai_Gmail__…` in Claude Code, `mcp__Gmail__…` in cloud sessions, or a user's own Gmail MCP server). Map the six operations from the actual schemas.

**Read-only connection** (no label removal or Trash): run a dry-run whatever was asked and say so first. Give each planned group a narrow Gmail search query the user can act on in Gmail, and note when it could match more than the plan. No drafts, sending or filters as workarounds.

**Accounts.** One connection is one account. Confirm it with a profile tool, or ask the user to confirm the address once. Keep IDs, journal and report per account.

**Threads.** If search returns thread IDs, read the threads and inventory only the in-scope messages. Use a thread-level write only if every message it touches has the same planned action.

**Pagination.** Call search page by page, passing tokens unchanged. Record each call as `{"page_token": <sent or null>, "ids": [...], "next_page_token": <returned or null>}` and validate:

    python3 scripts/inventory.py   # stdin: {"account_id", "query", "pages": [...]}

It rejects gaps, repeated tokens and bad IDs and returns the deduplicated `ids` (`complete: true`), which become the frozen inventory and the `plan.py` inventory entry.

**Context.** Read metadata in batches and keep only the fields a decision needs; open bodies or threads only for unclear messages.

**Helpers.** Run them from the skill directory (the folder with `SKILL.md`). No shell or Python 3.11+ means dry-run only.
