# Local projects and agent sessions

Use this pass when the user asks about scattered project folders, agent chats
or leftover worktrees. A normal cache cleanup does not authorize moving any of
them. Respect the entrypoint's retention, local-only, activity and privacy rules.
A request to organize files does not authorize deleting chats or branches.

## Inventory before deciding

1. Use the protected storage helper with --children on the chosen projects root
   and known local agent workspace roots. Keep a private source → destination
   map with evidence, consumers, size and rollback instructions. Distinguish
   deployed tools referenced by launch agents, runners or scripts, backups,
   disk images, standalone projects, loose reports and actual Git worktrees.
   Check service configuration, live jobs and open files. Dates, issue numbers,
   matching names and empty-looking directories are only clues.
2. For each local repository, match Git's primary and linked worktrees against
   local Codex and Claude session metadata. Include archived and child sessions,
   active turns, output directories and both original and current working paths.
   Check remote-control roots separately from pinned projects and recent folders.
   Preserve a configured shared parent and its access settings. Do not add every
   child as a remote root or stop sessions to make a directory removable.
3. For a repeatable read-only comparison, prepare a private JSON array from
   those observations, one record per path, for example
   `[{"app":"claude","cwd":"/local/repo/topic","archived":false}]`.
   Exclude chat text, titles, account data and credentials. Use a fresh private
   run directory and pipe the complete NUL-delimited output from one repo:

   ```sh
   set -o pipefail
   git -C "$repo" worktree list --porcelain -z |
     python3 "$skill_dir/scripts/project_review.py" --sessions "$run_dir/sessions.json" \
       > "$run_dir/review.json"
   ```

   Discard failed output. The helper uses lexical path components and assigns
   nested working directories to the deepest listed tree. It does not resolve
   aliases, inspect running jobs or decide what to delete. Unmatched paths can
   be other projects, deleted workspaces or standalone outputs. Investigate
   them independently. Missing metadata or zero matches never prove inactivity.

## Apply only the requested operations

- Confirm ownership from project evidence. Preserve unique files in a private
  local archive excluded from Git and build/deploy inputs. Check both paths and
  ancestors, reject links, collisions and unexpected mounts, preserve permissions,
  verify content and update live references. Prefer same-volume renames. Leave
  no compatibility symlinks. Remove empty wrappers only after checking hidden
  entries and consumers. Never commit private artifacts or local mappings.
- Use supported app actions for session moves. Verify the same session, history,
  destination, output location and archived state afterward. Moving a sidebar
  item may leave its execution directory unchanged. If unsupported, report the
  remaining dependency and keep the workspace. Do not rewrite live app databases,
  move transcripts by hand, change trust, or archive chats just to hide folders.
- Check current upstream and the exact merged PR head (including squash merges),
  local-only commits, detached tips, locks, submodules and
  `git status --porcelain --untracked-files=all --ignored`. Keep active, dirty,
  ambiguous or inaccessible trees. Recheck Git and consumers immediately before
  `git -C "$repo" worktree remove "$verified_path"` without force. Never sweep
  with a glob, blanket prune or reset. Branch deletion is separate and needs
  explicit scope and a verified recovery point. Never delete remote refs here.
- Verify the tree list, unchanged retained refs, project status, chat locations,
  remote roots and old path absence (including broken links). Record moves,
  removed allocations, retained items and gaps separately. A move frees no space.
