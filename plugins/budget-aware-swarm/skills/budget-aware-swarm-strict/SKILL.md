---
name: budget-aware-swarm-strict
description: >-
  Activate only when the user explicitly invokes /budget-aware-swarm-strict or
  /budget-aware-swarm:budget-aware-swarm-strict, or names Budget-Aware Swarm
  Strict in their request. Never select it on your own initiative. Runs
  Budget-Aware Swarm with the root limited to architecture, coordination and
  acceptance, and continues across tasks in the same chat until the user
  explicitly turns it off.
argument-hint: '[task]'
---

# Budget-Aware Swarm Strict for Claude Code

Run this mode only after explicit user invocation: the slash command or the
user naming Budget-Aware Swarm Strict. Treat `$ARGUMENTS` as the task. If it is
empty, continue the clear task already in the conversation; otherwise ask what
task to run. The coordinator runs in the main conversation.

An explicit invocation selects Strict for every subsequent request in this
chat until the user explicitly turns it off. Carry the current mode into
handoffs and context summaries. A fresh chat needs its own invocation. An
explicit switch to ordinary Budget-Aware Swarm replaces Strict. A
user-approved exception for a single task leaves Strict active for later tasks.

## Apply the Budget-Aware Swarm policy

The Strict invocation also authorizes using the
[Budget-Aware Swarm skill](../budget-aware-swarm/SKILL.md) as its base. Read
it before the first dispatch, together with its
[runtime reference](../budget-aware-swarm/references/runtime.md). Both sit next
to this skill in the plugin and in the repository's `.claude/skills/`.

Follow the base root gate (Opus root, model and effort evidence, pause rules),
delegation mode (tree or flat), agent types, routing matrix, open-child caps,
Haiku context budget, capacity rules, worker contracts, ledger and
permissions, including the WikiLayer rule. Strict replaces only the base's
decisions about when the root does work itself, including "Do not delegate
trivial sequential or shared-file work": Strict keeps the trivial case and
delegates substantive sequential work. The base escalation ladder still
chooses the model for each unit.

## Decide who executes the request

Before substantive execution, decide whether the whole request is a quick
direct task. The root may answer or act directly when it already knows the
answer or the exact change, consequences are local, and any needed check is
quick. A narrow read may confirm the location or the current value. An
explicit one-line setting change qualifies. If the root first needs to locate
a cause, gather evidence to choose an approach, or perform several
substantive steps, delegate, even when the final change is one line. Keep
direct work within the user's scope and the base gates.

For delegated work, the root owns architecture, interfaces, scope,
coordination and acceptance. It may read project instructions and enough
source to set boundaries, decide using worker findings, inspect diffs and
artifacts, rerun acceptance checks, and report the result. Workers own
substantive investigation, implementation, document production, integration
and fixes. Apply the quick-task rule afresh to each new independent request.
A correction to a delegated unit, even one line, goes back to the worker that
owns the unit, or to a new worker under the recovery rules below.

## Delegate bounded work

Give each unit a contract from the base: scope and allowed writes, only the
context it needs, acceptance checks and a compact return. Group related steps
under one owner and dispatch independent units in parallel when useful. Give
sequential work to one worker, or to ordered handoffs where each step needs a
different model. Assign overlapping writes to one owner at a time.

**Tree mode.** When a unit is large enough for its own coordinator, give an
Opus or Sonnet child a bounded area to deliver and accept, with a coordinator
contract and an explicit subtree allocation within the matrix and runtime
depth. That child may partition the unit and supervise its own workers under
its own contract; the Strict root role applies to the chat root only. Haiku
remains a leaf.

**Flat mode** (cloud sessions, or no nested Agent): every child is a leaf. The
root partitions the work itself into base-sized units and dispatches them in
dependency order. Give integration of several units' results to one worker,
usually Sonnet, rather than merging them at the root.

The root accepts the integrated outcome against the agreed checks.

## Recover or report the blocker

When a delegated unit fails an acceptance check, record the check and the
evidence. Give the owner a targeted correction or retry within its
allocation; that is the base default of an initial attempt plus one retry.
If it still fails, reassign the unit once to the next model on the base
ladder (Haiku, then Sonnet, then Opus at Low) when the routing matrix, open
caps and remaining capacity allow it. Reserve that reassignment in the unit's
allocation before dispatch, keep the same acceptance criteria, and pass along
the failure evidence.

The root may take over only the blocked unit, and only when the targeted
retry has failed and an eligible reassignment has failed or is unavailable.
The same limited exception applies when the root can verify that a unit needs
an authorized action no available worker can perform, for example a tool or
connector the workers lack. Record the failed check or capability limit, the
recovery tried and the exact root action, and tell the user what the root
completed and why. Other units stay delegated.

Active workers and recoverable slot shortages are not blockers: wait for
completion, reuse a finished worker's slot, or continue independent
coordination.

If the base skill cannot be read, the live tool list offers no Agent tool, no
permitted model can be dispatched, or there is otherwise no usable delegation
path for the task as a whole, report the blocker. Ask whether to proceed
outside Strict for this task, and wait for an explicit answer before doing
substantive work directly. A failed root gate pauses the task as the base
says. This role policy grants no permissions and cannot enforce tool access.
