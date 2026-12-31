# Agent skills and global rules

My personal skills for coding agents, in the `SKILL.md` format. `link.sh` links each folder in `skills/` into
`~/.claude/skills/` (Claude Code) and `~/.agents/skills/` (other agents), so edits here apply directly.

- Global rules for every project: `global/AGENTS.md`. `link.sh` links it as `~/.claude/CLAUDE.md`, `~/.gemini/GEMINI.md` and
  `~/.codex/AGENTS.md`, for whichever of those agents is installed.
- New skill: create `skills/<name>/SKILL.md`, then run `./link.sh`.
- New machine: clone this repo, then run `./link.sh`. It skips files that already exist, so move an existing global file away first.
- Skills that only work in Claude Code go in `claude_only` in `link.sh`.
- `~/.claude/skills/synced/` is managed by Claude's app and is not part of this repo.
