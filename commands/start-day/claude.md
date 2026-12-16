# Start Day

Morning briefing command. Run through each step below in order, then present a summary to the user.

## Step 1: Create today's two daily notes

Each day has two notes with the same path under two vaults. Use `date` to get the current date.

- **Work note:** `~/workspace/work-vault/daily/YYYY/MM/YYYY-MM-DD.md`, from `~/workspace/work-vault/templates/daily.md`. Holds `## Projects`, `#work` todos, the work `## Journal`, `## Tomorrow` and the work `## Worklog`. It stays on the work laptop.
- **Personal note:** `~/workspace/vault/daily/YYYY/MM/YYYY-MM-DD.md`, from `~/workspace/vault/templates/daily.md`. Holds `## Everyday`, `## Workout`, `#life` and `#side-projects` todos, the personal `## Journal`, `## Flashcards`, `## Tomorrow` and the personal `## Worklog`. This vault syncs to Jamie's non-work devices and is pushed to a private GitHub repo, so nothing about work goes in it.

For each note that doesn't exist, create the month directory (`mkdir -p`) and copy its vault's template, replacing `{{time}}` with the current `HH:MM`. If a template is missing, create the note with that vault's empty sections instead, and mention it in the briefing. If a note already exists, note that and move on.

Then check for work content that has leaked into the personal vault: a `projects/` folder in `~/workspace/vault`, a `## Projects` section or `#work` todos in the newest personal notes, or worklog entries about SALP work. Move anything you find to the matching place in the work vault (the same day's work note, or `~/workspace/work-vault/projects/`) and say so in the briefing. The personal vault is a git repo that the Obsidian Git plugin pushes to GitHub, so also check whether what you moved had already been committed (`git -C ~/workspace/vault log --oneline -- <path>`). If it had, say that in the briefing too: it is still in the repo's history, and rewriting that history waits for Jamie's say-so.

## Step 2: Pull forward yesterday's "Tomorrow" items

Do this in each vault separately: a work note's Tomorrow items go to today's work note, a personal note's to today's personal note.

Find the most recent daily note before today (check yesterday first, then go back up to 7 days). Read its `## Tomorrow` section.

If there are any items listed, add them to today's `## Todos` section (after any existing todos, before any blank line or next section). Do not duplicate items that are already in today's todos.

If the previous day's Tomorrow section is empty or the file doesn't exist, skip this step.

## Step 3: Carry forward open todos

Do this in each vault separately, so work todos stay in the work vault and `#life` and `#side-projects` todos in the personal vault. An item in the wrong vault moves, but the two directions have different rules, because the personal vault leaves this laptop and the work vault must not:

- **Into the work vault:** move any item in the personal note that is tagged `#work`, or that is about SALP, its systems, people or counterparties whatever its tag.
- **Into the personal vault:** move an item from the work note only when Jamie has tagged it `#life` or `#side-projects` and nothing in it names the firm, its systems, people or counterparties. If it does name them, leave it in the work note and say so in the briefing. Don't move an untagged or `#work` item across on your own judgement that it is personal; he retags the ones he wants moved.
- Give an untagged item the tag of the vault it sits in.

List every item you moved in the briefing.

Each note's `## Todos` is a snapshot of the list on that day. Jamie ticks or deletes items in the newest note only, so older notes still show those items as open. Do not merge the open items from several notes: that brings back everything he finished or dropped since. On 16 Nov it put six items ticked on 15 Nov back on the list, because 14 Nov still had them open.

1. Find the baseline: the newest note before today, going back up to 7 days, that start-day filled in. Its work note's `## Worklog` has an entry beginning `starting the day` (one older run wrote `start-day.`). Use the same date as the baseline in both vaults. A note without that entry was made from the bare template by an evening capture or a worklog entry, and holds only what was added that day.
2. Carry forward the baseline's unchecked `- [ ]` items.
3. Add the unchecked items from any notes newer than the baseline. Skip the template's empty `- [ ] ` placeholder and anything already carried. Ignore notes older than the baseline: the baseline already settled everything in them.
4. If no note in the window has the entry, use the newest note with real todos as the baseline and say so in the briefing.

Match items on their text after the checkbox, and add them to today's `## Todos` section after any existing todos. In the briefing, give the count and list only the items from step 3, since the rest is yesterday's list.

## Step 3.5: Check whether yesterday's /end-day ran

Look at the most recent personal daily note before today. If `- [ ] /end-day` in its `## Everyday` section is still unticked, Jamie skipped `/end-day` — and he has explicitly asked to be told off for this. Include a short, genuine scolding in the briefing (one or two sentences, pointed but good-humoured) reminding him the 5pm reminder exists for a reason. If several recent days in a row have it unticked, say so — the streak is part of the telling-off.

If it's ticked, skip this silently.

## Step 3.6: Today's workout

Read the Weekly Template table in `~/workspace/vault/evergreen/workout-plan.md` and find today's weekday. If the plan's `## This week` section has an entry for today, use that instead: it overrides the template for the current week. On Mondays, clear the previous week's entries from it. Write the session under the personal note's `## Workout` section as a checkbox, e.g. `- [ ] Push + Run (2km)`. For a run, add today's distance from the plan's Running table, counting weeks from its **Started** date, e.g. `- [ ] Run (easy): 3 km`. On a rest day write `Rest day` with no checkbox. If the note predates the section, add `## Workout` after `## Everyday` first. Don't write a second line if the section already has one.

For a gym session, copy that session's lines from the plan's `## Next targets` section as tab-indented sub-bullets under the checkbox (exercise, weight, sets x reps), so Jamie has the numbers on his phone in the gym. Put the same numbers in the briefing.

Then check how the week is going. Read the `## Workout` sections of this week's earlier daily notes (Monday to yesterday) and count the ticked sessions against the planned ones. Also look at the most recent week before this one: if the same session was skipped both weeks, say so (Full Body was skipped two weeks running in March).

Briefing line: today's session, then the week so far, e.g. "Full Body today. This week: Push ✓, Pull ✗, Legs + Run ✓." Skip the week summary if no earlier notes this week have a `## Workout` section.

## Step 3.7: Morning project review

Jamie runs his work as projects, one note each in `~/workspace/work-vault/projects/`. The frontmatter holds `status`, `priority`, `due`, `people`, `next`, `waiting_on` and `moved`, and the body has `## Done when`, `## Now`, `## Decisions`, `## Log` and `## Links`. The point of the review is that no active project goes quiet without Jamie choosing that, and that nothing waits on him unseen. `## Todos` stays for one-off tasks and life admin, so don't put project work there.

Agents in other sessions keep the notes current with the `project` command (`project --help`): Log lines, `next`, `waiting_on`, links and open decisions. Use it for every change you make in this step too, except `## Now`, which only this step writes.

1. Run `projects --decisions`. It lists every open decision across the active projects, grouped by project and numbered. They go first in the Projects briefing, each with its options and recommendation, so Jamie can answer them in one reply. When he answers one, run `project <slug> decided <number> "his answer"` with his words: it ticks the decision and logs the answer.
2. Run `projects`. It lists the active projects, most urgent first, and flags them `OVERDUE`, `DUE SOON` (within 7 days), `STALE` (nothing moved for two working days or more), `WAITING` and `DECISIONS n`.
3. Run `project-activity`. It lists Jamie's pull requests and his coding agent sessions since the previous working day, with each session's first ask and last reply. Match them to projects, reading a note with `project <slug> show` when the summary isn't enough, and draft suggested updates:
   - **Agent-owned fields:** a `next` that is already done (the PR it names merged, the thing it asks for happened), a `waiting_on` that cleared, plan or PR links missing from `## Links`, outcomes missing from the Log, and anything a session's last reply left for Jamie to decide that isn't under `## Decisions`.
   - **Jamie's fields:** a due date that has passed or a Done when that has been met, a project that looks finished or idle enough to park, and work that fits no project and might be a new one.
   Don't write any of it yet. The suggestions go in the briefing, and you apply the ones Jamie agrees to with `project <slug> next`, `waiting`, `link`, `log` and `decide`. If `project-activity` fails, say so in the briefing and carry on.
4. Rewrite `## Now` where the Log has moved past it. Only this step writes `## Now`: agents elsewhere log through `project` and leave it alone. A project needs a rewrite when its Log has a line dated on or after the baseline date from Step 3 (the last day start-day ran). Its `moved` date in the `projects` listing shows that without opening the note. For each one, read the note with `project <slug> show` and write `## Now` afresh from the Log: the current state in a few sentences. Rewrite, don't append, because the Log holds the history. Pass the text through the `debuzz` skill in `vault` mode and save what comes back verbatim, replacing only the lines under `## Now`. Skip a project whose new Log lines change nothing about its state, and rewrite one whose `## Now` plainly contradicts its Log even if the dates say otherwise. If `agy` is unavailable, save the text as written and say so in the briefing.
5. Pick today's moves: every project that is P1, `OVERDUE`, `DUE SOON` or `STALE`, plus a chase for each `WAITING` one. Take the action from the project's `next`, or from your suggested `next` when step 3 found the current one already done. If `next` is empty, the move is to set it.
6. Write them under the work note's `## Projects` section, one line each: `- [ ] [[slug]]: action (reason)`, where the reason is the flag in plain words, e.g. `(due Fri)`, `(stale, 4 working days)` or `(chase the vendor)`. P1s with no flag need no reason. If the note lacks the section, add `## Projects` at the top. Don't add a second line for a project that already has one.

Briefing, in this order: the open decisions from step 1, grouped by project; the summary line from `projects`; today's moves; one line naming the active projects that need nothing today; one line naming the projects whose `## Now` you rewrote; then the suggested updates from step 3, grouped by project, with Jamie's fields marked as his to decide.

## Step 4: Fetch today's calendar

Use the Google Calendar MCP connector to list today's events (midnight to midnight, local time) across all of Jamie's calendars. Include each event's time, title, and whether it has other attendees or a video link.

If the connector isn't connected or returns an error, skip this step and note it in the briefing as "calendar: not connected".

Format the output for the briefing:
- List all-day events separately
- Sort timed events chronologically
- Skip declined events
- Skip holiday calendar noise (public holidays, religious observances) unless they're relevant to the user's country (UK/US)

## Step 5: Email triage via Gmail

If the Gmail MCP connector isn't connected or returns an error, skip this entire step and note it in the briefing as "email: not connected".

### 5a: Fetch recent emails

Check what day of the week it is. If it's Monday, look back to Friday; otherwise look back to yesterday. Search the inbox for threads since that date (Gmail query `in:inbox after:YYYY/MM/DD`), up to about 50 threads.

### 5b: Read and triage

For the threads returned, read any that look like they might need action. Use your judgement — prioritise threads that look like they contain requests, deadlines, decisions, or action items over newsletters, notifications, and automated messages.

Categorise each actionable thread into one of:

- **Today** — needs a reply or action today (explicit deadlines, direct requests, time-sensitive)
- **This week** — important but not urgent (follow-ups, reviews, things with a few days' runway)
- **FYI** — worth knowing about but no action needed right now

Skip anything that's clearly noise (automated notifications, marketing, CI alerts).

### 5c: Create todos

For each **Today** and **This week** item, add a `- [ ]` todo under `## Todos` in today's work note (the inbox is the work account), ending `#work`. Prefix with `[email]` so they're easy to spot. Include the sender and a short description, e.g.:

```
- [ ] [email] Reply to Alice re: Q2 budget review (deadline today)
- [ ] [email] Review draft from Bob — feedback by Thursday
```

Don't duplicate items that already exist in today's todos.

## Step 6: Update cass index

Run `cass index` to pick up new sessions, then `cass health --json`. Health
reports `"index stale"` whenever nothing was indexed in the last 5 minutes, so
checking health first fails every morning and is not a sign of damage. Only if
health still fails after the incremental index, or reports an error other than
`index stale`, run `cass index --full` (it takes over 10 minutes, so run it in
the background). Report the status briefly in the briefing (e.g. "cass:
healthy" or "cass: rebuilt index").

## Step 6.5: Sync personhood taste files

Run `~/workspace/repos/agentfiles-private/scripts/sync-personhood.sh`. It mirrors the vault's `personhood/` into the private `personhood` repo that the claude.ai project reads, and pushes if anything changed. Mention it in the briefing only if it pushed or failed.

## Step 7: Git status across workspace repos

For each directory in `~/workspace/repos/*/`, run:
- `git status --porcelain` to check for uncommitted changes
- `git branch --show-current` to get the current branch

Only report repos that have uncommitted changes or are on a branch other than `main`/`master`. Skip clean repos on their default branch.

Run these in parallel where possible to keep things fast.

## Step 8: Write a worklog entry

Append it with `worklog-append` (it writes to the work note, stamps the time and matches the day's style), e.g.:

```
worklog-append 'starting the day. N meetings today, M repos with uncommitted work.'
```

Always begin the entry with `starting the day.`, because Step 3 uses it to tell the notes start-day filled in from template-only ones. Adjust the rest based on what you found in the previous steps. Keep it brief.

## Presenting the briefing

After all steps are complete, present a formatted summary to the user:

```
## Good morning

**Date:** [today's date, formatted nicely]

### Calendar
[all-day events, then timed events in order]

### Workout
[today's session and the week so far]

### End-day check
[scolding if yesterday's /end-day is unticked; omit section entirely if it ran]

### Projects
[open decisions first, grouped by project, from `projects --decisions`; then the summary line from `projects`, today's moves, the projects that need nothing today, the projects whose `## Now` was rewritten, and suggested project updates from PRs and agent sessions]

### Todos pulled forward
[items from yesterday's Tomorrow section, if any]

### Todos carried forward
[count carried in each vault from the baseline note, plus any items picked up from newer template-only notes, and any item moved between vaults]

### Email
[N new messages since yesterday]

**Today:**
[threads needing action today, with sender and subject]

**This week:**
[threads needing action this week]

**FYI:**
[notable threads, no action needed]

### Repo status
[repos with uncommitted work or non-default branches]

### cass
[index status: healthy/rebuilt, conversation count]

### Daily notes
[work and personal: created / already existed, and any leaked work content moved]
```

Keep it clean and scannable. The user wants to glance at this and know what their day looks like.
