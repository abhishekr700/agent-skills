---
name: ship-change
description: Take a finished change through merge request, merge, deploy, real-data updates and showing the result. Use when asking for a merge, deploying, or backfilling or correcting live data.
---

# Ship a change

The project's own release skill or `AGENTS.md` comes first for commands and order; this is how to work with the user around it.

## 1. Keep it reviewable
- Start with a short scope summary: what exists today, what is added, what is left out. Show the current state before the new one.
- One MR per change, small enough to read. Several independent changes are several MRs; a fix for an open MR goes on the same branch.

## 2. Prove the whole path
- Run real inputs through the same entry point production uses (the HTTP route, the CLI, the queue), not a function further in.
  A check that skips the first step can't see it fail.
- Several different real samples, not one. Where a model or the network is involved, repeat each one.
- Say what was not tested.

## 3. Ask once, then carry on
- When asking for a merge, ask in the same message for the steps after it (deploy, data load), naming each action and target.
  A merge alone, or "done", is not approval to deploy.
- Then watch the MR yourself and continue when it merges; the user shouldn't have to come back to say so.
  `scripts/watch_mr.sh <project path> <MR number>` in the background covers GitLab; it ends on merge, close or a failed pipeline.
- Approval covers what was shown. If the dry run shows anything more, stop and ask.

## 4. Deploy
- Wait for the build, dry-run, deploy, then wait for the service to finish starting before checking it.
- Confirm the new code is what is running (look for something only the new version has), then read the log for errors.

## 5. Real data
- Dry run or count first, and look for records that already exist.
- Save the old values somewhere that lasts, so it can be undone.
- Bulk changes: full backup with a tested restore first, then batches, each with an undo file saved before the commit.
- Change or load 1 or 2 records, check them, then the rest. Check the totals afterwards.

## 6. Show it
- UI change: the exact URL, the clicks to reach it, and a screenshot, on a page where the user's own data shows it.
- Say which records a feature or backfill does **not** cover, and when the user will first see it.
- Before reporting on another session's work, check what is live now.
- Say in plain words what is live, what is waiting for the user, and what is still unproven.
