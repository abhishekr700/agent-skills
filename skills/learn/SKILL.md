---
name: learn
description: End-of-session review. Proposes skill, CLAUDE.md, AGENTS.md and memory changes from this session's mistakes and steering.
disable-model-invocation: true
---

# /learn: improve the setup from this session

Goal: next session needs less steering. Outcome is a short list of proposed changes, applied only after the user picks.
"Nothing worth saving" is a valid answer.

## 1. Gather
- Session not compacted: review the conversation in context.
- Compacted (a summary is present): the early detail is gone. Spawn a subagent to read the transcript, the newest
  `.jsonl` in `~/.claude/projects/<cwd with / replaced by ->/`. Ask it for at most 10 candidate lessons, each with
  the quote or moment it came from. Not raw dumps.

Look for, strongest signal first:
1. The user correcting or redirecting me ("no, I meant...", "don't...", re-asking the same thing).
2. My mistakes: wrong assumption, claim retracted, command that failed for a predictable reason, rework.
3. Things I had to discover slowly that a note would have given me upfront.
4. Approaches the user confirmed worked well (worth keeping, not only failures).

## 2. Check what already exists
Read before proposing: `~/.claude/CLAUDE.md` (a link to `global/AGENTS.md` in the `agent-skills` repo), the project's `AGENTS.md`, the project memory dir
(`~/.claude/projects/<slug>/memory/`, index `MEMORY.md`), and skills in `~/.claude/skills/` and `.claude/skills/`.
Also any repo files that act as instructions for other agents (e.g. skill templates the repo deploys).

Drop a lesson if it's already recorded anywhere (including code comments, commit messages, READMEs), was a one-off,
or wouldn't have changed what I did.

## 3. Route each lesson to one home
| Lesson | Home |
|---|---|
| How the user wants me to work, everywhere | `global/AGENTS.md` in the `agent-skills` repo |
| Facts/rules about one repo, useful to any agent | that repo's `AGENTS.md` |
| Project state, decisions and their why | memory file + one index line |
| A procedure or domain knowledge needed only sometimes | a skill (edit an existing one if it covers the area; otherwise new): in that repo's `.agents/skills/` when it is about one project, in `agent-skills` when it helps everywhere |
| Must happen every time, no judgement | a hook (via the `update-config` skill) |
| Something agents elsewhere should learn | the source that deploys their instructions, not the deployed copy |

Also propose removals: entries that proved wrong, stale, duplicated or contradicted.

## 4. Keep context cost low
Always-loaded text costs every session: CLAUDE.md, AGENTS.md, `MEMORY.md` lines, skill names and descriptions.
- Always-loaded additions: one line each. Push detail into an on-demand place (skill body, memory file) and link it.
- Skill descriptions: one sentence, under ~25 words, saying what it does and when to use it.
- Skill bodies: only what changes behaviour; no background essays. Split into reference files if one grows past ~150 lines.
- Prefer editing or merging an existing line over adding one.

## 5. Propose
At most 5 proposals, most valuable first. Each:
- **N. Where**: file path (new / edit / delete)
- **Why**: the moment it came from, quoted if the user said it
- **Change**: the exact text, or a short diff

Then ask which to apply (e.g. "1, 3" / "all" / "none"). Don't edit anything before the answer.

## 6. Apply
Make the chosen changes. New memory files follow the memory format in the system prompt and get an index line.
Report in one or two lines what changed where. Don't commit; the user decides that.
