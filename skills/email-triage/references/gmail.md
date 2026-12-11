# Gmail

Map six operations to live tools before the first call, and never borrow tool names from another host: account identity, paged ID search, per-message label read, label counters, label removal, Trash. Then read only your host's file: [Codex](gmail-codex.md) or [Claude](gmail-claude.md).

**Account.** Verify every connection each run; use the profile ID (or the verified address) as the account key. Stop on ambiguity. Keep addresses out of public files.

**Query.** Gmail search syntax goes in the query; label filters take exact label IDs from the label list, not names. Dates: resolve the user's local calendar days to epoch seconds for `after:`/`before:` (literal dates mean midnight Pacific), search from one second early, then check message timestamps against the half-open range. Inbox is `INBOX` (plus `UNREAD` if selected). Archive scope excludes Inbox, Spam, Trash, drafts and sent-only mail as fits the request.

**Counts.** Label counters are label-wide snapshots, not query totals. Query counts come from a complete paged inventory; never subtract attempted changes.

**Writes.**
- Archive: remove `INBOX` and `UNREAD` on message IDs in one call. Avoid thread-level archive, which touches messages outside the plan.
- Trash: the Trash operation on message IDs. Never permanent delete or empty Trash.
- Batch label changes may return only a request-level success: it proves nothing per message.

**Readback.** After every chunk read the exact IDs and check labels: Trash needs `TRASH`; archive needs no `INBOX` and no `UNREAD`. Mark each ID succeeded, failed or unknown. At the end rerun the full search and the label counters.

**Restore.** Apply the journal deltas with label modification, removing `TRASH` only if the provider allows it; otherwise give the manual path in Gmail.
