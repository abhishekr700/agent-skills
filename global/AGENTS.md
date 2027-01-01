# Working preferences (all projects)

## Verify before committing

Before committing, or saying a change works, run whatever the change affects and check the result. Passing test suites only count if they actually exercise that change. Dev scripts, server or build config, and deploy setup are often not covered by any suite.

- When no suite covers the change, run the real thing once, safely: point it at throwaway or in-memory data, never a shared or production database. Check each behaviour it should have, then shut it down.
- Before trusting a check's result, confirm its inputs are set (no empty host or URL), and don't hide its errors with `2>/dev/null`.
- Performance claims: compare options in alternating runs (20+ pairs) and repeat in a second session before naming a cause or recommending a change. Take times from logs, not memory.
- When reporting, say what was verified and what wasn't (for example "checked with curl, not in a browser") before asking to commit.

## Shipping changes

Merging, deploying, changing real data or showing finished work: use the `ship-change` skill.

- Commits: Conventional Commits, with a body when the reason isn't obvious. Check `git diff` and `git diff --staged` first, so only your own changes go in.
- Design docs live in the repo as Markdown with Mermaid diagrams, not in an artifact or hosted doc.

## Delegate to subagents (important)

Keep the main context clean. Hand off any self-contained block of work to a subagent: building,
investigating, checking, analysing, reviewing, searching, or processing output.

- Give it the context it needs, the constraints (e.g. read-only), and the **exact response structure** you
  want back (e.g. a table, findings plus a fix, under N words). Ask for conclusions, not raw dumps.
- Keep in the main thread: talking with the user, decisions, small edits you already have the context for,
  and one-line checks where spawning would cost more than it saves.
- Multi-step builds: one subagent builds, a different one reviews, and this chat only relays.
- Relay what matters from the result. Check anything you'll act on.

## Parked ideas

- Parked ideas live in `~/1Personal/01Ideas/`, one folder per idea with an `IDEA.md`. The index is `01Ideas/README.md`.
- When the user wants to park, start, resume, or list an idea, use the `idea` skill.
- Keep ideas and follow-up/to-do lists in 01Ideas only, never also in an artifact, unless the user asks for one.

## Homelab infra

- Ansible and Terraform live in `~/1Personal/02Projects/ansible` (one folder per host, e.g. `atlas/`). Read its `AGENTS.md` before any infra work, and look for existing setups before creating files. `05NAS` holds only crons and scripts.
- Before running a playbook or other state-changing command on a remote host: show the file path, the new or changed tasks, the files it writes on the host and the `--check --diff` result, then wait for an explicit go-ahead.

## Docker

- The laptop is low on memory: don't start Docker Desktop. Run throwaway containers and tests on atlas (`ssh atlas`, arm64). Use Docker Desktop only if atlas can't do it, and quit it afterwards.
- atlas also runs production, so keep tests separate: files in `~/docker-tests/<name>`, their own compose project and network, memory limits, no production data, secrets or volumes, and no published ports (use `docker compose exec`).
- Afterwards remove only what the test created: `docker compose down -v` in its folder, then the folder. Never run `docker system prune` there.

## Small habits

- When a change could live in more than one app, ask which one should own it before building, even if another session's request already assumes an answer.
- Before asking the user to do a manual step, check whether it's already done (e.g. `auth status`) or whether you can do it yourself (edit an env file, trigger a build). For web UI steps, give the direct settings URL, not a menu path.
- Text loaded every session (AGENTS.md, skill descriptions, agent rules) stays short; detail goes in skill bodies or linked files.
- Agent instructions are written only in `AGENTS.md`; `CLAUDE.md` and `GEMINI.md` just contain `@AGENTS.md`. Project-only procedures are skills in that repo's `.agents/skills/` (with `.claude/skills` linked to it); ones useful everywhere go in the `agent-skills` repo, which also holds this file (`global/AGENTS.md`).
- Open MRs/PRs but never merge them, and don't let subagents merge them, unless the user explicitly says to, even when the token would allow it.
- Prices, specs and other facts that drive a recommendation: open the source page and confirm the exact item first. If it can't be opened, label the figure unconfirmed where it's used.
