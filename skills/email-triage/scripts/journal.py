#!/usr/bin/env python3
"""Offline, append-only Gmail triage journal. JSON in/out; never calls mail APIs.

init: {run_id, account, items:[{id, labels, action, category, reason, rule}]}
verify/rollback/verify-restore: {run_id, account, items:[{id, labels}]}.
Labels are fresh provider reads.
Omitted or null labels represent an unavailable provider read.
Actions: DELETE (trash), ARCHIVE (remove INBOX and UNREAD), MARK_READ.
Rollback is a proposed label delta, subject to provider capability and a fresh
precondition check immediately before execution. No operation is executed here.
"""
import argparse
import datetime
import fcntl
import json
import os
import stat
import sys

ACTIONS = {"DELETE": ({"TRASH"}, {"INBOX"}),
           "ARCHIVE": (set(), {"INBOX", "UNREAD"}),
           "MARK_READ": (set(), {"UNREAD"})}


def fail(message):
    raise ValueError(message)


def string(value, name):
    if not isinstance(value, str) or not value or len(value) > 512 or any(ord(c) < 32 for c in value):
        fail("invalid " + name)
    return value


def keys(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() or obj.keys() - set(required) - set(optional):
        fail("invalid fields")


def labels(value):
    if not isinstance(value, list) or any(not isinstance(x, str) or not x or len(x) > 512 or any(ord(c) < 32 for c in x) for x in value) or len(set(value)) != len(value):
        fail("invalid labels")
    return sorted(value)


def parse_input(data, command):
    keys(data, ("run_id", "account", "items"))
    run_id, account = string(data["run_id"], "run_id"), string(data["account"], "account")
    if not isinstance(data["items"], list) or not data["items"]:
        fail("items must be a nonempty list")
    result = []
    seen = set()
    for raw in data["items"]:
        required = ("id", "labels", "action", "category", "reason", "rule") if command == "init" else ("id",)
        keys(raw, required, () if command == "init" else ("labels",))
        mid = string(raw["id"], "id")
        if mid in seen:
            fail("duplicate message ID")
        seen.add(mid)
        item = {"id": mid, "labels": labels(raw["labels"]) if raw.get("labels") is not None else None}
        if command == "init" and item["labels"] is None:
            fail("initial labels required")
        if command == "init":
            if raw["action"] not in ACTIONS:
                fail("unsupported action")
            if "TRASH" in item["labels"]:
                fail("forward action already in Trash")
            if raw["action"] == "MARK_READ" and "INBOX" not in item["labels"]:
                fail("mark read requires inbox")
            item.update({k: string(raw[k], k) for k in ("action", "category", "reason", "rule")})
        result.append(item)
    return run_id, account, result


def timestamp():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def expected(item):
    add, remove = ACTIONS[item["action"]]
    return (set(item["labels"]) | add) - remove


def open_journal(path, create):
    flags = os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
    if create:
        flags |= os.O_CREAT
    fd = os.open(path, flags, 0o600)
    f = os.fdopen(fd, "r+", encoding="utf-8")
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_mode & 0o077:
            fail("journal must be a regular file with owner-only permissions")
        fcntl.flock(fd, fcntl.LOCK_EX)
        return f
    except Exception:
        f.close()
        raise


def read_events(f):
    f.seek(0)
    text = f.read()
    if text and not text.endswith("\n"):
        fail("journal has an incomplete final record; manual repair required")
    try:
        events = [json.loads(line) for line in text.splitlines()]
        if any(not isinstance(e, dict) or e.get("type") not in ("init", "verify", "verify-restore") for e in events):
            fail("invalid journal record")
        return events
    except json.JSONDecodeError:
        fail("invalid journal record")


def append(f, event):
    f.seek(0, os.SEEK_END)
    f.write(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n")
    f.flush()
    os.fsync(f.fileno())


def process(command, data, path, dry_run=False):
    run_id, account, items = parse_input(data, command)
    # A dry run cannot create or change a journal (or make mail calls).
    if command == "init" and dry_run:
        return {"dry_run": True, "items": [{"id": i["id"], "expected_labels": sorted(expected(i))} for i in items]}
    with open_journal(path, command == "init") as f:
        events = read_events(f)
        inits = [e for e in events if e.get("type") == "init" and e.get("run_id") == run_id]
        if len(inits) > 1:
            fail("duplicate run in journal")
        if command == "init":
            if inits:
                prior = inits[0]
                if prior.get("account") != account or prior.get("items") != items:
                    fail("run ID already exists with different account or plan")
                return {"status": "already_initialized", "run_id": run_id}
            append(f, {"type": "init", "time": timestamp(), "run_id": run_id, "account": account, "items": items})
            return {"status": "initialized", "run_id": run_id}
        if not inits or inits[0].get("account") != account:
            fail("unknown run or account mismatch")
        originals = {i["id"]: i for i in inits[0]["items"]}
        if any(i["id"] not in originals for i in items):
            fail("message ID not in run")
        latest = {}
        for event in events:
            if event.get("type") == "verify" and event.get("run_id") == run_id:
                if event.get("account") != account:
                    fail("account mismatch in journal")
                latest.update({i["id"]: i for i in event["items"]})
        results = []
        for current in items:
            original = originals[current["id"]]
            if current["labels"] is None:
                results.append({"id": current["id"], "status": "unavailable"})
                continue
            add, remove = ACTIONS[original["action"]]
            managed = add | remove
            actual = set(current["labels"])
            want = expected(original)
            matching = all((label in actual) == (label in want) for label in managed)
            in_valid_area = (
                original["action"] == "DELETE"
                or ("TRASH" not in actual and (original["action"] != "MARK_READ" or "INBOX" in actual))
            )
            previous = latest.get(current["id"], {})
            before = set(original["labels"])
            restored = in_valid_area and actual & managed == before & managed
            if command == "verify":
                status = "verified" if in_valid_area and matching else "mismatch"
                results.append({"id": current["id"], "labels": current["labels"], "status": status})
            elif command == "verify-restore":
                status = "unverified" if previous.get("status") != "verified" else (
                    "restored" if restored else "mismatch"
                )
                results.append({"id": current["id"], "labels": current["labels"], "status": status})
            else:
                if previous.get("status") != "verified":
                    results.append({"id": current["id"], "status": "unverified"})
                elif restored:
                    results.append({"id": current["id"], "status": "original_state"})
                elif not in_valid_area or not matching:
                    results.append({"id": current["id"], "status": "drift"})
                else:
                    results.append({"id": current["id"], "status": "plan", "if_labels": current["labels"],
                                    "add_labels": sorted((before - actual) & managed),
                                    "remove_labels": sorted((actual - before) & managed)})
        if command in ("verify", "verify-restore") and not dry_run:
            append(f, {"type": command, "time": timestamp(), "run_id": run_id, "account": account, "items": results})
        return {"run_id": run_id, "account": account, "dry_run": dry_run, "items": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("init", "verify", "rollback", "verify-restore"))
    parser.add_argument("--journal", required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        output = process(args.command, json.load(sys.stdin), args.journal, args.dry_run)
        print(json.dumps(output, ensure_ascii=False))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
