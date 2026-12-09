# Classify by evidence and current state

| Decision | Common cases | Evidence to check |
| --- | --- | --- |
| Trash obvious noise | Ads, promotions, marketing, automated job digests of any age, low-value social alerts, expired one-time codes, obsolete technical messages, useless duplicates | Verify the automation and intent. Direct recruiter mail, interview invitations and replies to applications carry a different purpose. Use content and sender evidence together. |
| Archive and mark read | Receipts, successful payment confirmations, completed order documents, closed tickets and correspondence, handled information, resolved security events | Confirm resolution where it matters. Read changes to terms or policies for effective dates, deadlines and obligations before archiving. |
| Keep active | Unpaid bills, financial or document requests, shipments in transit, replies owed, renewals, suspicious security events, personal mail, actionable legal and administrative notices | Preserve unread and inbox status. An old date or expired deadline cannot establish that the obligation ended. |
| Preserve during review | Finance, tax, court and legal, medical, insurance, personal, security, KYC, infrastructure access, invoices, contracts and important attachments | Resolve contradictory evidence. Prefer useful history in archive once closed. Respect the purpose of flags and user labels. |

Assess the actual sender and purpose for Apple Hide My Email and other relay messages. The relay address identifies a routing channel. Use trustworthy original envelope/MIME headers, message context and corroborated related messages to recognize a recruiter, receipt or marketing digest. Resolve ambiguous identity before applying sender-specific rules.

## Link related events

Use the verified mailbox as the outer boundary of every group. Use the identifier as shared by the service. Preserve the casing and significant characters of opaque IDs. Normalize only where the provider defines normalization. Search by exact object and inspect chronology; a matching sender, topic, subject or amount alone is insufficient. Use message time as evidence of chronology only when it reflects the event time.

| Object | Key |
| --- | --- |
| Server | Provider and server ID |
| Invoice | Supplier and invoice ID |
| Order | Merchant and order ID |
| Parcel | Tracking number |
| Domain | Registrar and domain name |
| Bank event | Financial account and event type, plus event/due-period evidence before deciding supersession |
| Software release | Repository and package, with version/branch and compatibility where relevant |
| Ticket | Service and ticket ID |
| Subscription | Service and account or subscription ID |

Compare a later payment with the invoice number and supplier first, then the billing account, amount, currency and billing period when available. Verify that the payment covers the obligation and check reversals or a later reopening. A later payment for another invoice leaves the first open.

For repeated alerts, retain the latest useful evidence of each distinct obligation. Check if a newer message actually supersedes an older one, including a renewal, a ticket closing or reopening, or a newer release for the same package and channel. A later advertisement, partial payment, or independent obligation cannot supersede a real deadline. Treat an unavailable body or inaccessible supporting record as uncertainty when it matters.

## Orders and deliveries

Track order placement, payment, dispatch, transit, intermediary warehouse, dispatch to the destination, customs, pickup readiness and receipt by the user. Arrival at a warehouse or pickup point leaves the delivery open. Follow all linked legs when tracking numbers change. Keep the last useful update and all pickup documents, invoices needed for clearance or disputes, and relevant support. Once the user or supported evidence confirms actual receipt, archive important documents and archive or Trash routine obsolete tracking as the approved policy permits. Keep open claims, returns and warranty cases in view. When receipt is unverified, keep what may be needed.

## Offline checks

Run `python3 scripts/classify.py` from the skill directory with JSON via stdin. Prepare `{"messages":[...]}` from the semantic reading. A record contains `id`, `account_id`, `target` (true only for inventory candidates), `kind`, `status`, and when appropriate `occurred_at` (timezone-aware ISO 8601), `object`, and `facts`. Use the [classifier](../scripts/classify.py) constants and decision branches for the machine vocabulary. Provide the risk, important, starred and user-label signals. Use a specific `reminder_topic` to distinguish independent obligations on the same object. For invoice matching, provide normalized `account`, `amount`, `currency` and `period` in `facts` when known.

The output includes account, ID, action, reason, category, related IDs and whether archive marks read. Use it as conservative evidence for the plan. For cases the helper does not resolve, apply the semantic workflow above. Include only normalized evidence needed for this decision. Pass no message body, title, credentials or one-time codes into the utility.
