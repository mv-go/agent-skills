#!/usr/bin/env python3
"""Classify explicit, normalized evidence; never fetch or mutate mail.

Input: {"messages": [{"id", "account_id", "target", "kind", "status",
"occurred_at", "object", "facts"}]}. target defaults to false. object is a
mapping with a type and the type-specific identifiers in OBJECT_KEYS. facts
may contain account, amount, currency and period for payment matching.
Only target=true records are returned as decisions. Timestamp ordering requires
ISO 8601 timestamps with timezones. Unknown or incomplete evidence is kept.
"""
from collections import Counter
import datetime as dt
import json
import sys

OBJECT_KEYS = {
    "server": ("provider", "server_id"),
    "invoice": ("provider", "invoice_id"),
    "order": ("merchant", "order_id"),
    "parcel": ("tracking_number",),
    "domain": ("registrar", "domain"),
    "bank_event": ("account", "event_type"),
    "release": ("repository", "package"),
    "ticket": ("service", "ticket_id"),
    "subscription": ("service", "subscription_id"),
}
NOISE = {"advertisement", "marketing", "job_digest", "social_noise", "expired_code", "obsolete_technical"}
HISTORY = {"receipt", "payment_confirmation", "completed_order_document", "closed_ticket", "completed_correspondence", "processed_information", "resolved_security"}
# States that keep a payment or history record open.
OPEN_STATES = {"reopened", "unpaid", "reversed", "refunded", "chargeback", "action_required", "failed", "pending"}
PROTECTED = {"finance", "tax", "legal", "medical", "insurance", "personal", "security", "identity", "infrastructure", "invoice", "contract", "important_attachment"}


def key(message):
    obj = message.get("object")
    if not isinstance(obj, dict):
        return None
    typ = obj.get("type")
    fields = OBJECT_KEYS.get(typ)
    account = message.get("account_id")
    if not fields or not isinstance(account, str) or not account.strip():
        return None
    values = [obj.get(field) for field in fields]
    if not all(isinstance(v, str) and v.strip() for v in values):
        return None
    return (account, typ, *values)


def timestamp(message):
    try:
        parsed = dt.datetime.fromisoformat(message.get("occurred_at", "").replace("Z", "+00:00"))
        return parsed if parsed.utcoffset() is not None else None
    except (ValueError, TypeError, AttributeError):
        return None


def later(a, b):
    ta, tb = timestamp(a), timestamp(b)
    return ta is not None and tb is not None and tb > ta


def compatible_payment(a, b):
    """Equal invoice key required; reject any conflicting available facts."""
    if key(a) is None or key(a) != key(b) or a["object"]["type"] != "invoice":
        return False
    fa, fb = a.get("facts", {}), b.get("facts", {})
    if not isinstance(fa, dict) or not isinstance(fb, dict):
        return False
    for field in ("account", "amount", "currency", "period"):
        x, y = fa.get(field), fb.get(field)
        if x is not None and y is not None and str(x) != str(y):
            return False
    return True


def identity(message):
    account, mid = message.get("account_id"), message.get("id")
    if not all(isinstance(x, str) and x.strip() for x in (account, mid)):
        return None
    return account, mid


def classify(messages):
    counts = Counter(identity(m) for m in messages if identity(m) is not None)
    groups = {}
    for message in messages:
        k = key(message)
        ident = identity(message)
        if k and ident and counts[ident] == 1:
            groups.setdefault(k, []).append(message)
    decisions = []
    for m in messages:
        if m.get("target") is not True:
            continue
        kind, status = m.get("kind"), m.get("status")
        group = groups.get(key(m), []) if key(m) else []
        related = []
        action, reason, category = "KEEP", "INSUFFICIENT_OR_CURRENT", "UNKNOWN"
        protected = m.get("protected") is True or m.get("category") in PROTECTED or m.get("important") is True or m.get("starred") is True or bool(m.get("user_labels"))
        if identity(m) is None:
            reason = "INVALID_TARGET"
        elif counts[identity(m)] != 1:
            reason = "DUPLICATE_IDENTITY"
        elif kind in {"personal_message", "recruiter_message", "interview", "application_reply", "claim", "return", "warranty"} or status in {"open_claim", "action_required", "suspicious"}:
            reason, category = "ACTIVE_COMMUNICATION", "COMMUNICATION"
        elif kind in HISTORY and status not in OPEN_STATES:
            action, reason, category = "ARCHIVE", "COMPLETED_HISTORY", "HISTORY"
        elif kind in NOISE and not protected:
            action, reason, category = "DELETE", "ROUTINE_NOISE", "NOISE"
        elif kind in {"invoice", "payment_failure", "payment_reminder"}:
            category = "PAYMENT"
            # The confirmation itself must not report a failed, pending or reversed payment.
            matches = [x for x in group if x.get("kind") == "payment_confirmation" and x.get("status") not in OPEN_STATES
                       and later(m, x) and compatible_payment(m, x)]
            # A later reversal or renewed obligation invalidates the earlier success.
            contradicting_kinds = {"payment_reversal", "refund", "chargeback", "invoice_reopened", "payment_failure", "payment_reminder", "invoice"}
            matches = [x for x in matches if not any(
                (later(x, y) or timestamp(y) is None) and (y.get("kind") in contradicting_kinds or y.get("status") in OPEN_STATES)
                for y in group
            )]
            if matches:
                action, reason = "ARCHIVE", "MATCHING_PAYMENT"
                related = [x["id"] for x in matches if isinstance(x.get("id"), str)]
        elif kind == "parcel_update":
            category = "PARCEL"
            # A warehouse or pickup point is not proof the recipient received it.
            claims = [x for x in group if x.get("kind") in {"claim", "return", "warranty"} and x.get("status") != "closed"]
            delivered = [x for x in group if x.get("kind") == "parcel_update" and x.get("status") == "received_by_user" and later(m, x)]
            # A subsequent non-receipt event can invalidate an earlier state.
            delivered = [x for x in delivered if not any(
                y.get("kind") == "parcel_update" and y.get("status") != "received_by_user" and (later(x, y) or timestamp(y) is None)
                for y in group
            )]
            if delivered and not claims:
                action, reason = "ARCHIVE", "PARCEL_RECEIVED"
                related = [x["id"] for x in delivered if isinstance(x.get("id"), str)]
        elif kind == "reminder" and status == "active":
            category = "REMINDER"
            topic = m.get("reminder_topic")
            newer = [x for x in group if isinstance(topic, str) and topic.strip()
                     and x.get("reminder_topic") == topic and x.get("kind") == "reminder"
                     and x.get("status") == "active" and later(m, x)]
            if newer:
                action, reason = "ARCHIVE", "SUPERSEDED_REMINDER"
                related = [x["id"] for x in newer if isinstance(x.get("id"), str)]
        decisions.append({"id": m.get("id"), "account_id": m.get("account_id"), "action": action, "reason": reason, "category": category, "related_ids": related, "mark_read": action == "ARCHIVE"})
    return {"decisions": decisions}


def main():
    data = json.load(sys.stdin)
    if not isinstance(data, dict) or not isinstance(data.get("messages"), list) or not all(isinstance(x, dict) for x in data["messages"]):
        raise ValueError("Expected an object containing a messages array of objects")
    json.dump(classify(data["messages"]), sys.stdout, ensure_ascii=False)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
