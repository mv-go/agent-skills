# Classification

| Decision | Typical mail | Check first |
| --- | --- | --- |
| DELETE | Ads, marketing, automated job digests, low-value social alerts, expired codes, obsolete technical mail, useless duplicates | Automated and no obligation. Direct recruiter mail, interviews and application replies are not noise. |
| ARCHIVE | Receipts, successful payments, completed order documents, closed tickets, handled information, resolved security events | Resolution confirmed. Policy or terms changes: read for dates and obligations first. |
| KEEP | Unpaid bills, requests, parcels in transit, owed replies, renewals, suspicious security events, personal mail, actionable legal or admin notices | An old date or passed deadline does not prove the obligation ended. |
| Protect | Finance, tax, legal, medical, insurance, personal, security, KYC, infrastructure access, invoices, contracts, important attachments | Never DELETE. Archive only once closed. |

Relay addresses (Hide My Email, forwarding) identify a channel, not the sender. Use trustworthy headers and corroborating messages; a display name alone is weak.

## Related events

Group only within one verified account and by the exact object key, keeping the ID's case. Sender, subject or amount alone do not link messages.

| Object | Key |
| --- | --- |
| Server | provider + server ID |
| Invoice | supplier + invoice ID |
| Order | merchant + order ID |
| Parcel | tracking number (follow re-labelled legs) |
| Domain | registrar + domain |
| Bank event | account + event type, plus due period |
| Release | repository + package (+ channel) |
| Ticket | service + ticket ID |
| Subscription | service + subscription ID |

- **Payment** settles an invoice only if it is later, matches the invoice ID and supplier, its known account, amount, currency and period agree, and no later reversal, refund, reopening or new reminder exists.
- **Reminders**: keep the latest per distinct obligation. Ads, partial payments and unrelated obligations never supersede a real deadline.
- **Parcels**: warehouse or pickup-point arrival is not receipt. After confirmed receipt archive documents and drop routine tracking. Keep anything tied to open claims, returns or warranty.
- Unreadable body or missing related record where it matters means uncertainty: keep the message.

## Offline helper

`python3 scripts/classify.py` reads `{"messages":[...]}` on stdin. Record fields: `id`, `account_id`, `target` (true for inventory candidates, false for context), `kind`, `status`, and where known `occurred_at` (ISO 8601 with timezone), `object` (`type` plus key fields), `facts` (`account`, `amount`, `currency`, `period`), `reminder_topic`, and the flags `protected`, `category`, `important`, `starred`, `user_labels`. The vocabulary is the constants at the top of the script. Output is conservative evidence (action, reason, related IDs); unresolved cases fall back to the rules above. Never pass bodies, subjects, credentials or codes.
