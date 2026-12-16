This is Jamie's work Obsidian vault for SALP: project notes, the work side of each day's note, and work reference notes. It is not a software project; there are no build tools, tests, or linters.

## It stays on the work laptop

This vault holds firm information, so it must never sync to Jamie's personal devices. Don't connect it to Obsidian Sync (the Sync core plugin is off in `.obsidian/core-plugins.json`; keep it off), don't move or copy anything from it into the personal vault at `~/workspace/vault` (which does sync), and don't link out to personal notes in a way that needs their content copied here. The personal vault is also a git repo pushed to GitHub; this one is not. Don't run `git init` here, add a remote, or install the Obsidian Git plugin in it.

The personal vault keeps the personal side of each day: `## Everyday`, `## Workout`, the personal `## Journal`, `## Flashcards`, `#life` todos and the personal worklog. Its rules are in its own AGENTS.md.

## Structure

- `daily/YYYY/MM/YYYY-MM-DD.md`: the work side of each day, from `templates/daily.md`. Notes from 21 Oct 2026, when SALP work started, onwards; earlier notes stayed in the personal vault. Work entries from the personal Journals of 21 Oct to 19 Nov were moved verbatim into these notes' `## Journal`.
- `projects/`: one note per live work project, plus `projects.base`, the dashboard view of them.
- `attachments/`: files that work notes embed or link.
- `snippets/`: work scripts and reusable text, e.g. `snippets/salp-loc-count/loc.sh`.
- Reference notes at the root, e.g. `[[NAV error notes]]`, `[[salp-loc-reduction]]`, `[[SA]]`.

## Conventions

- Markdown for Obsidian: wiki-links, callouts and properties are fine. Use `[[wiki-links]]` to notes in this vault, preferring the bare note name.
- No `# Title` heading at the top of a page; `##` is the highest heading level in the body.
- Style follows `~/workspace/vault/STYLEGUIDE.md` (British English, no em dashes, Oxford comma).
- Run agent-written prose in project notes (`## Now`, research write-ups) through the `debuzz` skill in `vault` mode and save what comes back verbatim. Skip it for worklog entries, todos, frontmatter and edits under about a sentence.

## Daily notes

- **`## Projects`**: the day's project moves, which `/start-day` writes from the morning project review. Jamie ticks them, and `/end-day` reviews them in the evening.
- **`## Todos`**: one-off work tasks, each ending `#work`. `/start-day` carries open items forward and adds `[email]` items from the work inbox. Project work goes in `## Projects`, not here.
- **`## Journal`**: Jamie's own thinking about work, in his words. Entries are timestamped and verbatim: never paraphrase, polish or expand them. The Hammerspoon quick note (⌘⇧N, then ⌘↩) writes here.
- **`## Tomorrow`**: work items for the next morning; `/start-day` pulls them into `## Todos`.
- **`## Worklog`**: the machine layer, agent-written records of what got done. Append with `worklog-append` (this vault is its default). Clean up Jamie's shorthand into clear entries in the worklog register.

## Projects

One note per live work project, named by its slug (`projects/<slug>.md`, from `templates/project.md`). The `projects` command lists the active ones for review, and `projects.base` shows them in Obsidian.

Change a note with the `project` command (`project --help`), not by editing the file. It works from any directory, locks the note, writes it in one step, and refuses rather than guesses when a slug or a section is unclear. `project <slug> show` prints a note. Each part of a note has an owner:

- **Jamie's:** `status` (active, parked, someday, done), `priority`, `due`, `people` and `## Done when`. Change them only when he says so. A draft you write for him to confirm is fine. `project <slug> status <value>` is for when he has said so.
- **Agents':** `next` (`project <slug> next`), `waiting_on` (`project <slug> waiting`) and `## Links` (`project <slug> link`). `next` is one concrete action; the command quotes it, because YAML drops a value that starts with `#`.
- **`## Log` and `moved`:** written by `project <slug> log`, newest first, which also adds the entry to the day's worklog. `worklog-append --project <slug>` is the same thing. Add Log lines through the command rather than by hand, so `moved` stays right. Jamie's own remarks go in the Log in his words.
- **`## Decisions`:** what is waiting on Jamie, one open decision per line as a checkbox: the question, then the options, a recommendation, the source (a PR, plan link or session) and the date added, e.g. `- [ ] Merge #2009 now or after the next release? Options: now; after release. Recommend: after release. Source: #2009. (23 Nov)`. Agents add them with `project <slug> decide`, whenever a reply ends with something he has to decide. When Jamie answers, the agent he answered runs `project <slug> decided <number or text> "his answer"`, which ticks the line and puts the answer in the Log, in his words where possible. `projects --decisions` lists the open ones.
- **`## Now`:** the current state in a few sentences. Only `/start-day` rewrites it, from the Log, through the debuzz pass. Agents elsewhere leave it alone: they log, and the morning run folds the Log in.

When Jamie starts a new project, create its note with `project new <slug>` and ask him for the "Done when" line rather than inventing one.
