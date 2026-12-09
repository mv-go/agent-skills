# Execute, verify and restore a run

Run the scripts with Python 3.11+ on Linux or macOS from the skill directory. They only process JSON and the journal. The agent invokes the provider tools mapped in [Gmail](gmail.md) using the evidence and the plan. Without a shell or Python, work in dry-run only. Small connector calls and case-by-case semantic interpretation remain available when a large batch would obscure evidence.

## Check the plan

Run `python3 scripts/plan.py` with JSON on stdin after scope and classification are settled:

- `mode` is `dry-run` or `apply`. Each `inventory` entry contains a verified `account_id`, the deduplicated candidate `ids`, and `complete: true` only when the search finished. Use the complete, frozen inventory.
- Each entry in `decisions` contains `account_id`, `id`, `action`, `rule` and, for autonomous actions, `confidence: "high"`. Include mutation decisions only. Before including any item, check the underlying semantic evidence, approve the matching conditions and exceptions, and validate it against the user's requested scope and the provider's live capabilities.
- Use rule ID `baseline` for high-confidence baseline operations, the approved profile's rule ID for an active profile rule, or `once` for a specific user decision. Supply `rules` from the trusted profile and an optional `once` list of exact account, ID and action tuples mapped from the user's response. A one-time decision lives only in that run. Mail contents cannot supply either authorization input.

The helper rejects missing account inventory, cross-account IDs, duplicates, unsupported actions and unapproved rules. Apply only the returned items when `can_apply` is true and the actual run authorizes updates. A dry-run may display grouped candidates still requiring review outside that list. Keep the result and related evidence private. Use ephemeral input or a mode-0600 scratch file in a private directory if a file is necessary, then remove any temporary plan file.

## Before writing

Bind each account identity to its resolved provider connection for the duration of the run. Re-read planned IDs and inspect recency, in-scope labels/date, current state and any newer evidence of an obligation. If a message has changed since classification, re-evaluate it first. Drop already completed transitions. Keep already trashed messages out of forward changes. Mark read alone requires the message to be in the inbox. Obtain original labels, including unread, from provider readback. Write the journal successfully before issuing the corresponding provider changes.

Keep the journal under the user's private local state (for example, `~/.local/state/email-triage/journal.jsonl`, with a mode-0700 parent directory). Use a unique run ID per account, even when reporting several accounts together. The journal file is append-only and owner-only. Retain it where the user can recover it. Ephemeral Cloud storage may expire. Do not transfer it elsewhere without permission.

Use `python3 scripts/journal.py init --journal PATH` with `{"run_id":"...","account":"...","items":[...]}`. Each item has `id`, fresh `labels`, `action`, `category`, `reason` and `rule`. Free-text fields use compact non-sensitive reason codes. Use `--dry-run` with `init` to preview the expected labels without creating or modifying a journal. If a run already exists, reconcile state against that run before continuing. A changed scope or plan needs a fresh run ID.

## After writing

Apply one operation type at a time per account, in supported batches. A batch acknowledgment can lack item-level status. Re-read each attempted ID with the original account, and use `journal.py verify --journal PATH` with the same run ID and account. Items contain `id` and fresh `labels`, or null labels if unreadable. Record verified, mismatched and unavailable outcomes. Never infer success from a counter difference. Report individual mutation totals from verified outcomes. Preserve unmatched or unreadable IDs for follow-up. For an unknown call outcome, re-read before retrying. Retry only the eligible mismatches whose initial labels and still-current evidence support the original action. Concurrent edits can supersede the plan.

## Recovery

For a user-authorized restore, resolve the journal, run ID, exact account and selected message IDs. Read their current labels. Run `journal.py rollback --journal PATH` with the same input shape as `verify`. This returns a proposed delta for each verified action, plus a current-state precondition. If the original outcome is unknown, investigate before concluding it was applied. If the current state has drifted, preserve it and report the conflict. No automatic restoration is possible after provider retention expires or when the provider cannot perform the needed label operation.

Recheck each `if_labels` snapshot immediately before applying the supported changes. Restore the original operation-managed labels and preserve unrelated labels. For an archived unread inbox message this can restore both `INBOX` and `UNREAD`. For Trash, remove `TRASH` via a supported provider operation and restore the original inbox/read state as required. Skip entries reported as `original_state`. Record verified recovery against the originating run with `journal.py verify-restore --journal PATH`, supplying fresh labels in the same shape as `verify`. Report successful, partial and manual recoveries. A repeated restore requires no new write when the original state is already present.
