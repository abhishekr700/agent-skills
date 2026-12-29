---
name: deep-review
description: Deep pre-merge/pre-release review of a branch or diff in any repo — correctness, data and migrations, security, deploy and rollback, tests, scope discipline. Use when asked for a deep, thorough or release review of a branch, MR/PR or diff.
---

# Deep review

Find the defects that would hurt after merge: wrong results, lost or corrupted data, leaked secrets, failed deploys, scope creep. Read-only: report, don't fix.

## Ground rules

- **Read-only by default.** Never commit, push, merge, tag, or run state-changing commands (migrations, deploys, seeds, writes to APIs or databases) against shared or prod systems. Running local test suites against throwaway/in-memory data is fine. If a check needs a state change, list it under "Not verified".
- **No style nits** unless the caller asks. Formatting, naming taste and "could be cleaner" don't belong here.
- **Every finding is verified.** Open the code and confirm the defect is real before reporting it. If you can't confirm it, drop it or put it under "Not verified" as a question.
- **Every finding has a failure scenario**: concrete input/state → what goes wrong → who notices. No scenario, no finding.

## 1. Scope the review

1. Establish base and head. Default: merge-base with the default branch (`git merge-base origin/main HEAD`) to `HEAD`. Use what the caller names if given.
2. Run:
   - `git log --oneline <base>..<head>` — the commit story.
   - `git diff --stat <base>..<head>` — the size and shape; note migrations, config, CI, Dockerfiles, lockfiles.
   - `git diff <base>..<head>` — read it in full, file by file.
3. Find the intent: a spec, plan, MR/PR description, issue, or ADR (`docs/`, `specs/`, `plans/`). Read it. It defines the stated scope for the scope check.
4. Separate **new in this change** from **pre-existing**. Only new defects (or pre-existing ones the change makes worse or newly reachable) are findings. Mention notable pre-existing issues briefly in "Not verified" or a one-line note, not as findings.

## 2. Load the project lens

Look for a project-specific review skill: `.claude/skills/*review*/SKILL.md` (also `.agents/skills`, `skills/`). If one exists, read it and apply it as an extra lens on top of this one. It encodes local invariants, deploy facts and commands; trust it over generic assumptions, but still verify against the code.

Also read the repo's `AGENTS.md` / `CLAUDE.md` / `README` for conventions and the test commands.

## 3. Review through each lens

Work through every lens in `references/lenses.md`. Each has concrete questions. Skip a lens only if the change cannot touch it, and say so in one line.

Lenses: correctness and edge inputs · data integrity and migrations · concurrency and idempotency · error handling and retries · security and privacy · external calls · deploy and rollback · tests · operability · scope discipline.

**Method:**
- Read the code, not just the diff. For every risky hunk, open the whole function, its callers and its callees. Bugs live at the boundary between changed and unchanged code.
- Trace one realistic input end to end through the new path (request → validation → storage → response/side effects).
- Compare model/ORM definitions to migrations column by column when both exist.
- Run the test suites if it's safe (local, throwaway data). Note which tests actually exercise the change.
- Before writing each finding, re-open the cited line and confirm it says what you think.

## 4. Severity

- **Critical** — data loss/corruption, secret or PII leak, security hole, prod outage, or a deploy that breaks on release. Blocks merge.
- **Important** — wrong results in a realistic case, missing release step, test that hides the risk, unrecoverable failure mode, scope well beyond what was asked. Fix before merge or explicitly accept.
- **Minor** — real but low-impact defect, edge case unlikely in practice, small scope creep. Can follow up.

Verdict: **Not ready** if any Critical; **Ready with fixes** if any Important; else **Ready**.

## 5. Output

Use exactly this structure (template with an example in `references/report-template.md`):

```
Verdict: <Ready | Ready with fixes | Not ready> — <one-line reason>

## Findings
### Critical
1. `path/file.ext:123` — <defect>
   Failure: <concrete scenario>
   Fix: <suggested fix>
### Important
...
### Minor
...
(write "None" under an empty severity)

## Scope check
- In scope: <what the change does that the spec/request asked for>
- Beyond scope: <speculative generality, special-case machinery, extra features — each with file refs>

## Release checklist
1. <ordered step needed to ship safely: migrations, env vars, config, release order, post-deploy check, rollback>

## Not verified
- <what you couldn't check and why: needs prod access, needs secrets, no test covers it, ...>
```

If the caller names an output file, write the full report there and reply with a short summary (unless the caller asks for a different reply format, which wins): the verdict, counts per severity, the top 3 findings in one line each, and the file path. Otherwise return the full report.
