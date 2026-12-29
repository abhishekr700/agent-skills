---
name: idea
description: Create, resume, update, or list parked ideas in ~/1Personal/01Ideas. Use when the user wants to park an idea, start a new idea, pick one back up, check what's parked, or move an idea into 02Projects.
---

# Ideas

Parked ideas live in `/Users/abhishekranjan/1Personal/01Ideas/`. Each idea is one folder with an `IDEA.md`, plus optional working files. The index is `01Ideas/README.md`, and the template is `01Ideas/_template/IDEA.md`.

## Create a new idea

1. Pick a short kebab-case folder name, for example `home-inventory-app`.
2. Copy `_template/IDEA.md` into the new folder as `IDEA.md`.
3. Fill in the name, dates (today's date), and whatever the user has already said. Leave sections blank rather than inventing content.
4. If the idea changes an existing project, set `Project` to that project's absolute path and write file paths relative to it. Otherwise leave it as `none`.
5. Add a row to the index table in `01Ideas/README.md`.

## Resume an idea

1. Read `IDEA.md` and any working files in the folder. If `Project` is set, work in that folder and read its `AGENTS.md` or `CLAUDE.md` first.
2. Set `Status` to `active` and update `Last touched`.
3. Work on the next step. Before finishing, update "Where it stands", "Next step", and "Open questions" so the next session can pick up cleanly.
4. Update the index row to match.

## Park an idea

1. Set `Status` to `parked`, update `Last touched`, and record the next step.
2. Update the index row.

## Move an idea into 02Projects

1. Create the project in `02Projects/` using the next free number, following the existing naming pattern.
2. Set the idea's status to `active`, and set `Project` in `IDEA.md` to the new project's absolute path.
3. Update the index row.

Never delete an idea folder. Use `dropped` instead.

## List ideas

Show the index table. Open an idea's `IDEA.md` only when the user names it.
