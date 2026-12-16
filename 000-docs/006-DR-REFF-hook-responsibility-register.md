# Hook and memory responsibility register

**Status:** current as of 2026-12-16 · **Scope:** agent sessions that work on the platform's
seven repositories · **Bead:** `bd_000-projects-31azs.10.1`

This register says which automation runs on which session event, who owns it, and what time
budget it must meet. It is the sanitized, public half of the register. Machine-specific hook
registrations, script paths and private tooling names are kept in the private operations
repository, by owner decision of 2026-12-16.

## Rules

1. **Every hook has one owner and one responsibility.** A hook that cannot be given both is
   removed.
2. **Budgets.** Session start, all synchronous hooks together: under 5 seconds. A guard that
   runs on a tool call: under 1 second. Pre-commit: under 15 seconds.
3. **No new session-start hook** unless this register is updated first with its owner, its
   responsibility and a measured time.
4. **No hook reads from or writes to the governed Brain.** Lessons reach the Brain only through
   the reviewed proposal gate (`scripts/lesson_proposal.py`), then capture, then governance.
   Ambient retrieval is owned by a separate program and is gated on measured retrieval accuracy.
5. **A hook never creates, merges or deletes a branch**, and never bypasses a required check.
6. **Enforcement travels with the code.** A gate that protects a repository lives in that
   repository (pre-commit configuration, CI), not in a session hook on one maintainer's machine.

## Register

| Event | Responsibility | Owner | Scope | Mode | Budget | Measured |
| --- | --- | --- | --- | --- | --- | --- |
| Session start, before compaction | Load task-tracker workflow context | Task tracking (estate) | user; also lab, audit-harness, rollout-gate project scope | sync | session start | 0.15 to 0.20 s |
| Session start | Open a usage-analytics session | Maintainer tooling | user | sync | session start | not measured |
| Session start | Report agent status to the maintainer's desktop | Maintainer tooling | user | sync | session start | not measured |
| Session start | Report agent state to the terminal multiplexer | Maintainer tooling | user | sync | session start | not measured |
| Session start | Initialize design-skill session state | Design skill | user | sync | session start | not measured |
| Session start, prompt, question, plan approval, notification, stop, session end | Relay to the maintainer's phone | Maintainer tooling | user | async, except permission requests | none (async) | not applicable |
| Prompt submitted | Count prompts; report status | Maintainer tooling | user | sync | guard | not measured |
| Before a shell command | Inject the commit and pull-request standard on a commit or PR command | Estate standards | user | sync | guard | 88 to 112 ms |
| Before a shell command | Guard contributions to third-party repositories | Contribution skill | user | sync | guard | 49 to 53 ms |
| After a file edit | Track edits; track design-skill edits | Maintainer tooling; design skill | user | sync | guard | not measured |
| Permission request | Relay the request to the maintainer's phone | Maintainer tooling | user | sync | guard | not measured |
| Stop | Account for tokens; report status; save design state | Maintainer tooling; design skill | user | mixed | none | not measured |
| Session end | Close the analytics session; report status | Maintainer tooling | user | mixed | none | not measured |

Project scope: the umbrella registers no hooks. Lab, audit-harness and rollout-gate each
register the task-tracker context loader on session start and before compaction; the command is
identical to the user-scope one and runs once. Core, J-Rig and the dashboard register none.
Enabled plugins ship none.

Hooks marked "not measured" have side effects (notifications, analytics writes) and were not run
for timing.

## Findings (2026-12-15 inventory)

1. **The session-start budget is at risk on paper.** Five synchronous hooks run at session
   start. The measured one takes about 0.2 seconds, but two declare timeouts at or above the
   5-second budget and three declare none.
2. **Shell-command guards are within budget**, at about 0.16 seconds together.
3. **Four synchronous hooks on hot paths declare no timeout**: two on prompt submission, one
   after file edits, one on permission requests. A hung relay would stall the session. Each
   should declare a timeout of 1 to 2 seconds or run asynchronously.
4. **Project-scope duplication is harmless** and is kept, so a member checkout works for a
   contributor who lacks the user-scope hook.
5. **Memory has a single owner.** No hook captures or retrieves Brain memory.

No hook was changed by this inventory. Shared user-scope hooks are outside the platform's
authority; findings 1 and 3 are recommendations to their owner.

## Maintenance

Update this register in the same pull request as any change to a project-scope hook. Re-run the
inventory when the user-scope count changes, and record the private half in the operations
repository.
