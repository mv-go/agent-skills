# Apply, verify, restore

Helpers need Python 3.11+ on Linux or macOS and run from the skill directory with JSON on stdin. They never touch mail; the agent calls the provider tools.

## Plan check

`python3 scripts/plan.py` with:

- `mode`: `dry-run` or `apply`.
- `inventory`: per account `{"account_id", "ids", "complete": true}` from the frozen inventory.
- `decisions`: mutations only, each `{"account_id", "id", "action", "rule", "confidence": "high"}`. `rule` is `baseline` (DELETE/ARCHIVE), an approved profile rule ID, or `once` for an exact user decision.
- `rules`: from the profile; `once`: exact `{account_id, id, action}` tuples from the user's answers.

Apply only the returned `items`, and only when `can_apply` is true. Keep temporary input in a private mode-0600 file and delete it afterwards.

## Before writing

Stop the account on an unverified identity, an unsupported operation, unclear state or a journal error. Re-read the planned IDs. Re-classify anything that changed; drop finished transitions and already trashed messages; MARK_READ needs INBOX. The journal must be written before any provider call:

`python3 scripts/journal.py init --journal PATH` with `{"run_id", "account", "items": [{"id", "labels", "action", "category", "reason", "rule"}]}`, where `labels` are the fresh labels and the text fields are short reason codes. `--dry-run` previews without writing. Use one run ID per account; a changed plan needs a new run ID. Journal: `~/.local/state/email-triage/journal.jsonl` (directory 0700), append-only, owner-only. In a cloud session it lasts only for the session; say so before apply.

## After writing

One operation type at a time, per account, in supported batches. Re-read every attempted ID and run `journal.py verify` with `{"run_id", "account", "items": [{"id", "labels"}]}` (null labels if unreadable). Count only `verified` results; never infer success from counters. On an unknown outcome re-read before retrying, and retry only mismatches that the current state still supports.

## Restore

Only on the user's request. Read current labels and run `journal.py rollback` with the `verify` input shape. For each `plan` item re-check `if_labels`, then apply `add_labels` and `remove_labels`; skip `original_state`, report `drift` and `unverified`. Record the result with `journal.py verify-restore`. Trash recovery depends on provider retention.
