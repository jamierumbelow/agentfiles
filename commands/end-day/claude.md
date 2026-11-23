# End Day

Evening wrap-up ritual, the counterpart to `/start-day`. **This command is interactive — Jamie must be present.** Its whole purpose is to create small moments where Jamie generates his own thinking — the flashcard phrasing and the occasional taste answer. The agent does everything _around_ those moments (searching, formatting, filing, syncing) but never the generating itself. Do not answer for him, and do not write flashcards he hasn't approved.

Target: the whole ritual should take Jamie about five minutes.

## Step 1: Locate today's notes

Each day has two notes with the same path under two vaults: the work note at `~/workspace/work-vault/daily/YYYY/MM/YYYY-MM-DD.md` (projects, work todos, work Journal, work worklog; stays on the work laptop) and the personal note at `~/workspace/vault/daily/YYYY/MM/YYYY-MM-DD.md` (Everyday, Workout, personal Journal, Flashcards; syncs to Jamie's non-work devices). If either doesn't exist, create it from its vault's `templates/daily.md` as `/start-day` does (month directory, `{{time}}` replaced).

Read through both notes, paying particular attention to both `## Journal` sections. Jamie logs to them over the course of the day, and may add todos or things to remember there. Read through them and ensure that you capture everything relevant; Jamie would much rather see more noise than lose some signal. Anything you file from the work note stays in the work vault.

## Step 1.5: Log the workout

Read the personal note's `## Workout` section. Jamie ticks the session and writes notes under it in shorthand, or pastes in what Strong or Whoop recorded.

- **Ticked, with notes:** add the session to `~/workspace/vault/evergreen/workout-log.md` (see below).
- **Ticked, no notes:** log the session name only. Don't ask for sets or reps.
- **Unticked, and a session was planned:** ask once whether he got it in, naming the session ("Did you get Full Body in?"). If he did, tick it and log what he says. If he didn't, log `*Skipped.*` plus his reason if he gives one. The log already records skips, and they show patterns.
- **Rest day, or no section:** skip this step.

In the log, put the session under the current week's heading, `## Week of D Month YYYY` with Monday's date. Create the heading after the last entry if it isn't there yet, with a `---` above it. Then add `### Weekday D — Session`. Copy the existing entries' format: a table per lift with one column per set (`16kg x 8`), and runs as `**Run** — 3.0km, 6:40/km, avg HR 155bpm, 129m elevation`, with only the fields he gave. Keep his comments as written, in italics. Don't invent or pad numbers. If the session is already in the log (logged earlier in the day), don't add it twice.

Then update that session's entry in `## Next targets` in `~/workspace/vault/evergreen/workout-plan.md`: the next weight and reps for each lift, with what he did in brackets. Go up a step only when he hit the top of the rep range on every set; if he went past the range, go up more than a step. Carry over anything he said about pain or form.

## Step 1.6: Evening project review

The counterpart to `/start-day`'s morning review. Project notes live in `~/workspace/work-vault/projects/`, and the work vault's AGENTS.md says which parts agents may edit.

1. Run `projects`. A project moved today if its `moved` is today. Agents set that through the `project` command (`project --help`), so today's Log entries are already in the notes.
2. Lines Jamie ticked in the work note's `## Projects` count as moves even without a Log entry. Log each one with `project <slug> log 'done: <the line's action>'`.
3. Run `project-activity --since <today>` for today's pull requests and coding agent sessions. Work that clearly belongs to a project counts as a move too: log each outcome that isn't in the project's Log yet with `project <slug> log`, one entry per outcome rather than one per PR. Work that fits no project goes in the question in step 6 as a possible new project. Don't guess a project for it.
4. For each project that moved, update `next` and `waiting_on` from today's entries with `project <slug> next` and `project <slug> waiting`. Leave `## Now` alone: `/start-day` rewrites it from the Log in the morning.
5. Run `projects --decisions` and show Jamie the open decisions, grouped by project. When he answers one, run `project <slug> decided <number> "his answer"` with his words: it ticks the decision and logs the answer. Passing is fine, and they stay open for the morning.
6. Ask Jamie one question covering every unticked line in the work note's `## Projects`, any active project now stale for three working days or more, and the suggestions from step 3 that are his to decide (a passed due date, a Done when that looks met, a project that looks finished, a possible new project), e.g. "These didn't move today: project-a, project-b. bny-sftp's Done when looks met; mark it done? Anything to note, or park any?" Passing is fine. Log what he says to each project in his words with `project <slug> log`. Change `status` (`project <slug> status`), `priority`, `due` or `## Done when` only when he says so, and change `next` or `waiting_on` only as he says.

## Step 2: Harvest SRS candidates (silently, before talking to Jamie)

Gather candidate **facts worth remembering** from these sources only:

- Today's two `## Journal` sections — Jamie flags anything he wants to remember there
- Recent Readwise highlights (last day or two), via the `readwise` skill

Do **not** mine the `## Worklog` or coding-agent sessions (cass) for candidates. Work findings are the agents' learning, not Jamie's; he rejected every worklog-derived candidate when this was tried.

Distill to a shortlist of **3–7 one-line facts**, each with its source. These are facts, not cards — "Mochi's API allows one concurrent request per account (learned during sync debugging)", not question/answer pairs. Selection criteria:

- Prefer durable knowledge: mechanisms, numbers, definitions, gotchas likely to recur
- Skip ephemera: PR numbers, today's todo states, one-off incident details
- Skip things Jamie obviously already knows cold

If nothing qualifies, say so plainly. Never pad the list to look productive.

Cards live in the personal vault, which syncs to Jamie's non-work devices, and in Mochi. A card from the work Journal must hold general knowledge only (a finance or regulatory term, a mechanism): never firm names, counterparties, positions, internal systems, numbers from the books, or anything else specific to SALP. If a fact can't be stated without those, drop it.

### Flashcard todos

Separately, check both notes' `## Todos` for open items that ask for a card, such as `Flashcard *The Little Street* (Vermeer, c. 1658)` or `Make flashcards for …`. Jamie has already chosen these, so put them ahead of the shortlist, outside its 3–7 limit, and draft them in step 4. On 16 Nov end-day missed two of these because it only looked at the Journal and Readwise.

For a painting or other artwork, write three cards in the `Art` deck: one each for title, artist and date. Each card's prompt is the image plus the property (`![[image]]`, then `Title`), and the answer is that one value. If the image isn't in the vault, save the museum's public-domain copy to `attachments/` and embed it. Get the artist and date from the museum's own record if the todo doesn't give them. Tick the todo once its cards are written.

## Step 3: Occasional taste question

There is no journal prompt; Jamie writes the Journal himself during the day. Do not ask "what did you learn today?" or similar.

Ask one short question only when either is true (otherwise skip straight to step 4):

- Today's note mentions something he ate, read, watched, listened to, or stayed at — ask how it was
- Otherwise, roughly one evening in three (`$(( 10#$(date +%j) % 3 )) -eq 0`) — ask about the thinnest file among `FOOD`, `TRAVEL`, `MUSIC`, `SCREEN`, and `BOOKS` in `personhood/`, e.g. "A hotel you'd go back to, and why?" or "An album you've had on repeat lately?"

One question, answerable in a sentence. File the answer per the `personhood` skill's taste format (Loved / Liked / Didn't work / Want to try, his words for the why) and log it in `updates.md`. Passing is fine; don't re-ask the same question the next time.

## Step 4: Build flashcards together

Present the shortlist from step 2. For each fact Jamie wants to keep:

- Jamie supplies or approves the phrasing — especially the answer, which should be in words he'd naturally recall
- Format as a flashcard callout under the personal note's `## Flashcards` per the `flashcards` skill, checkbox `- [ ]`
- Questions use the "Thing / property" format ("Mochi API / concurrency limit"), not natural-language questions

Skipped candidates are simply dropped — they don't carry over.

## Step 5: Sync to Mochi

Run the import from the `flashcards` skill for all unsynced `- [ ]` cards across the vault (not just today's). Mark synced cards `- [x]`. Report the count and any failures.

## Step 6: Close out the day

- Ask if anything should go under `## Tomorrow`. Work items go in the work note's, personal ones in the personal note's.
- Tick `/end-day` in the personal note's `## Everyday` checklist. If other Everyday items are unchecked, mention them once, without nagging.
- Run `~/workspace/repos/agentfiles-private/scripts/sync-personhood.sh` so tonight's answers reach the claude.ai project. If it pushed, remind Jamie that the project picks up changes only when he taps sync on the GitHub source in claude.ai.
- Write a closing worklog entry with `worklog-append 'wrapping up. N cards to Mochi.'`

## Summary

End with a compact recap:

```
## Day closed

- Workout: [session logged / skipped / rest day]
- Projects: N moved, M didn't [names, and anything parked], D decisions still open
- Flashcards: N created, M synced to Mochi
- Tomorrow: [items or "nothing queued"]
```
