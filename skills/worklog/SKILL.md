---
name: worklog
description: >-
  Append timestamped entries to Jamie's daily worklog in
  `~/workspace/work-vault/daily/` (work) or `~/workspace/vault/daily/`
  (personal). Use proactively after completing tasks, making commits or PRs,
  finishing research, or reaching any meaningful milestone. Write alongside
  Jamie rather than in generic assistant prose.
---

# Worklog

The daily note is a running log shared between Jamie and agents. Add one entry
per meaningful milestone.

## Appending an entry

One command, no other steps:

```bash
worklog-append "Opened [salp#8457](https://github.com/SALP-Strategy/salp/pull/8457): By person / By page toggle on /system/access."
```

It works out today's path (`~/workspace/work-vault/daily/YYYY/MM/YYYY-MM-DD.md`),
creates the note from that vault's `templates/daily.md` if needed, stamps the
current time, matches the day's style (plain `HH:MM - ` or bulleted
`* HH:MM - `), and appends inside `## Worklog`. It prints the line it wrote, so
there is no need to read the note before or after. It rejects em dashes and
multi-line entries; fix the text and rerun.

Pass a single-quoted string if the text contains backticks or `$`. Only use
`--date YYYY-MM-DD` / `--time HH:MM` when Jamie asks you to backfill.

## Project work

When the work belongs to one of Jamie's projects, use the `project` command in
place of `worklog-append`:

```bash
project cicd-speedup log "opened #2013: writer watch only gates releases with destructive DDL"
```

It writes the same worklog entry, with a `[[slug]]` link, and adds the line to
the top of the project note's `## Log`, which also brings the note's `moved`
date up to date. Don't run `worklog-append` as well, or the entry doubles, and
don't start the entry with the project's name, because the link carries it.
`projects --slugs` lists the slugs. When the work fits no project, use plain
`worklog-append` and don't guess a slug.

`project --help` covers the rest: `next`, `waiting` and `link` keep the note's
other fields current, and `decide` records anything a reply leaves for Jamie to
decide. `worklog-append --project <slug>` still works and is the same code as
`project <slug> log`.

## Which vault

Jamie has two vaults with separate daily notes:

- **Work vault** (`~/workspace/work-vault`), the default. Stays on the work
  laptop. Everything about SALP goes here: code, PRs, systems, people,
  counterparties, positions, numbers.
- **Personal vault** (`~/workspace/vault`), with `--personal`. Syncs to Jamie's
  non-work devices through Obsidian Sync, so work content must never land in
  it. Use `--personal` only for workouts, life admin, side projects and edits
  to personal vault notes. When unsure, leave it off.

`project` and `--project` are work-only: `--project` refuses `--personal`, and
`project` never writes to the personal vault. If the work vault is missing,
both fail rather than falling back to the personal vault; don't work around
that.

If the sandbox blocks writes to either vault, request escalation rather than
skipping the entry.

## Writing style

The worklog register from `~/workspace/vault/STYLEGUIDE.md`:

- casual, fragmentary, present-tense
- concise, but specific enough to be useful later
- British English
- no em dashes

Name the repo, PR, file, decision, or outcome when that makes the entry more
useful on reread. Avoid assistant phrasing such as "completed the task",
"successfully implemented", or "investigated the codebase". Write like a
collaborator keeping notes during the day.

## What to log

- completed tasks or meaningful subtasks
- commits, PRs, merges, and releases
- finished research with findings, not just "looked into X"
- decisions, discoveries, blockers, and handoffs

Prefer outcome over process noise. Collapse several small steps into one entry.
Don't log every file edit, failed attempts with no learning value, anything
already in today's note, or "starting work".

## Editing other sections

Only touch `## Todos`, `## Tomorrow`, or other sections when Jamie asks. Then
read the note, edit it directly, and leave `## Everyday`, `## Flashcards`, and
other people's entries alone. Every `## Todos` item ends with one tag, and the
tag decides which vault's note it goes in:

- `#work`: professional tasks. Work vault.
- `#life`: life admin, family, personal finance. Personal vault.
- `#side-projects`: side projects (e.g. lgtm). Personal vault.

## Examples

```text
11:43 - Added `write-dtos` skill to ABM. Covers the kebab-case GET / camelCase POST rule, response DTOs, validation, pagination, and inheritance patterns.

17:31 - PR created: [infrastructure#37957](https://github.com/worldcoin/infrastructure/pull/37957).

18:58 - Read through a Polsia ops JSON snapshot. Pulled out growth rates, ad performance, execution mix, and a few metric mismatches for a quick sanity check.
```
