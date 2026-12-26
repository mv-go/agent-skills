"""Join one Git worktree inventory to private session metadata. Never mutate."""
import argparse
import json
import os
import sys
from pathlib import PurePosixPath


def path(value):
    if (not isinstance(value, str) or not value.startswith("/") or
            value.startswith("//") or ".." in PurePosixPath(value).parts or
            str(PurePosixPath(value)) != value or value == "/" or "\0" in value):
        raise ValueError("expected a normalized absolute local path")
    return PurePosixPath(value)


def review(raw, sessions):
    if not raw.endswith(b"\0\0") or not isinstance(sessions, list):
        raise ValueError("incomplete worktree or session input")
    trees = {}
    for block in raw[:-2].split(b"\0\0"):
        fields = os.fsdecode(block).split("\0")
        if not fields[0].startswith("worktree "):
            raise ValueError("missing worktree path")
        root = path(fields[0][9:])
        if root in trees:
            raise ValueError("duplicate worktree")
        flags = {f.split(" ", 1)[0] for f in fields[1:]}
        reasons = sorted(flags & {"locked", "prunable", "bare", "detached"})
        if not trees:
            reasons.append("primary")
        trees[root] = {"path": str(root), "flags": reasons, "references": []}

    unmatched = []
    for item in sessions:
        if not isinstance(item, dict) or item.get("app") not in ("codex", "claude"):
            raise ValueError("unknown session source")
        cwd = path(item.get("cwd"))
        matches = [p for p in trees if cwd == p or p in cwd.parents]
        if not matches:
            unmatched.append(str(cwd))
            continue
        owner = max(matches, key=lambda p: len(p.parts))
        trees[owner]["references"].append({
            "app": item["app"], "archived": item.get("archived") is True,
        })
    return {"worktrees": list(trees.values()), "unmatched": unmatched}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sessions", required=True, type=argparse.FileType("r"))
    args = parser.parse_args()
    try:
        result = review(sys.stdin.buffer.read(), json.load(args.sessions))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
