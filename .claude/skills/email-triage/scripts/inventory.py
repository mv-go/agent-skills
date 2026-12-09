#!/usr/bin/env python3
"""Check that recorded search pages form one complete inventory; never calls mail APIs.

For hosts that call the search tool page by page (no Code Mode), record each
call in order and pass the record on stdin:
{"account_id": "...", "query": "...", "pages": [{"page_token": null,
"ids": ["..."], "next_page_token": "..."}, ...]}
page_token is the token sent with that request (null for the first page);
next_page_token is the one the response returned (null or "" on the last page).
Output: {"account_id", "query", "complete": true, "page_count", "count", "ids"}
with IDs deduplicated in first-seen order. Any gap, loop, or bad ID fails.
"""
import json
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def token(value):
    require(value is None or isinstance(value, str), "invalid page token")
    return value or None


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def inventory(data):
    require(isinstance(data, dict), "expected an object")
    require(nonempty(data.get("account_id")), "account_id is required")
    require(isinstance(data.get("query"), str), "query is required (may be empty)")
    pages = data.get("pages")
    require(isinstance(pages, list) and pages, "pages must be a nonempty list")
    ids, seen_ids, seen_tokens = [], set(), set()
    expected = None
    for number, page in enumerate(pages, 1):
        require(isinstance(page, dict), f"page {number} is not an object")
        sent = token(page.get("page_token"))
        require(sent == expected, f"page {number} was not requested with the previous next_page_token")
        require(isinstance(page.get("ids"), list), f"page {number} has no ids list")
        for mid in page["ids"]:
            require(nonempty(mid), f"page {number} has an invalid ID")
            if mid not in seen_ids:
                seen_ids.add(mid)
                ids.append(mid)
        expected = token(page.get("next_page_token"))
        if expected is not None:
            require(expected not in seen_tokens, "search repeated a page token")
            seen_tokens.add(expected)
    require(expected is None, "last page still has a next_page_token; inventory is incomplete")
    return {"account_id": data["account_id"], "query": data["query"], "complete": True,
            "page_count": len(pages), "count": len(ids), "ids": ids}


def main():
    try:
        print(json.dumps(inventory(json.load(sys.stdin)), ensure_ascii=False))
    except (ValueError, TypeError) as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
