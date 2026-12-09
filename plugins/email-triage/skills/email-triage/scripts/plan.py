#!/usr/bin/env python3
"""Check normalized decisions against a complete inventory and approved policy.

Input JSON fields: mode, inventory, decisions, optional rules and once.
Return exact approved account/ID/action tuples and whether apply is authorized.
This script does not read mail, write journals, or change policy.
"""
import json
import sys

ACTIONS = {"DELETE", "ARCHIVE", "MARK_READ"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identity(decision):
    return decision["account_id"], decision["id"], decision["action"]


def nonempty_string(value):
    return isinstance(value, str) and bool(value.strip())


def plan(data):
    mode = data["mode"]
    require(mode in ("apply", "dry-run"), "invalid mode")
    scope = {}
    for entry in data["inventory"]:
        account = entry["account_id"]
        ids = entry["ids"]
        require(nonempty_string(account) and account not in scope, "invalid or repeated account")
        require(entry["complete"] is True, "account inventory is incomplete")
        require(isinstance(ids, list) and all(map(nonempty_string, ids)), "invalid inventory IDs")
        scope[account] = set(ids)
    require(scope, "missing scope")

    rules = {}
    for rule in data.get("rules", []):
        rule_id = rule["id"]
        require(nonempty_string(rule_id) and rule_id not in {"baseline", "once"}
                and rule_id not in rules, "invalid or repeated rule ID")
        rules[rule_id] = rule

    once = {identity(decision) for decision in data.get("once", [])}
    selected = []
    seen = set()
    for decision in data["decisions"]:
        account, message, action = identity(decision)
        rule_id = decision["rule"]
        require(account in scope and message in scope[account], "decision outside frozen scope")
        require((account, message) not in seen, "repeated decision for a message")
        require(action in ACTIONS, "unsupported mutation")
        seen.add((account, message))
        if rule_id == "once":
            require((account, message, action) in once, "no exact one-time authorization")
        else:
            require(decision.get("confidence") == "high", "decision requires further review")
            if rule_id == "baseline":
                require(action != "MARK_READ", "mark read requires an explicit rule or instruction")
            else:
                rule = rules.get(rule_id)
                require(rule and rule.get("status") == "approved" and nonempty_string(rule.get("approval")),
                        "rule is not approved")
                require(rule.get("action") == action and rule.get("account_id") in (None, account),
                        "rule does not authorize this action and account")
        selected.append({"account_id": account, "id": message, "action": action, "rule": rule_id})

    return {"mode": mode, "can_apply": mode == "apply", "items": selected}


def main():
    try:
        print(json.dumps(plan(json.load(sys.stdin)), ensure_ascii=False))
    except (KeyError, TypeError, ValueError) as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
