"""Tests for scripts/project, and for the decisions that scripts/projects reads.

Each test builds a throwaway work vault and personal vault (VaultTest), runs the
real scripts against them, and compares the bytes of the notes before and after.

Run: python3 -m unittest discover -s scripts/tests
"""

import fcntl
import importlib.machinery
import importlib.util
import os
import shutil
import subprocess
import sys
import textwrap
import unittest
from unittest import mock

from test_worklog_append import SCRIPTS, VaultTest

SLUG = "example-project"
NOTE = textwrap.dedent(
    """\
    ---
    status: active
    priority: P1
    due: 2026-11-20
    people:
      - Ada
      - Grace
    next: "Merge #12"
    waiting_on: ""
    moved: 2026-11-16
    ---
    ## Done when

    The thing works, and Jamie says so.

    ## Now

    Half built.  Two spaces, a tab\tand an é stay as they are.

    ## Decisions

    ## Log

    - 16 Nov 09:00: first entry

    ## Links

    - [plan](https://example.com/plan)
    """
)
NOTE_TEMPLATE = (
    '---\nstatus: active\npriority:\ndue:\npeople: []\nnext: ""\nwaiting_on: ""\nmoved:\n---\n'
    "## Done when\n\n## Now\n\n## Decisions\n\n## Log\n\n## Links\n"
)
WHEN = ("--date", "2026-11-18", "--time", "10:30")
MERGE_2009 = (
    "- [ ] Merge #2009 now or after the next release? Options: now; after release. "
    "Recommend: after release. Source: #2009. (18 Nov)"
)


def load_script(name):
    """Import a script in-process, with both vault variables pointed away from the real vaults."""
    loader = importlib.machinery.SourceFileLoader(
        f"{name.replace('-', '_')}_under_test", str(SCRIPTS / name)
    )
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    nowhere = {"WORKLOG_WORK_VAULT": "/nonexistent/work", "WORKLOG_VAULT": "/nonexistent/personal"}
    with mock.patch.dict(os.environ, nowhere), mock.patch.object(sys, "dont_write_bytecode", True):
        loader.exec_module(module)
    return module


class ProjectTest(VaultTest):
    def setUp(self):
        super().setUp()
        (self.vault / "templates" / "project.md").write_text(NOTE_TEMPLATE)
        self.path = self.note(SLUG, NOTE)

    def note(self, slug, text):
        path = self.vault / "projects" / f"{slug}.md"
        path.write_bytes(text.encode())
        return path

    def text(self, path=None):
        return (path or self.path).read_bytes().decode()

    def ok(self, *args):
        result = self.run_script("project", *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def refused(self, *args, code=1):
        result = self.run_script("project", *args)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result

    def assert_changes(self, before, after, *changes):
        """`after` is `before` with each (old, new) pair swapped once and no other byte changed."""
        expected = before
        for old, new in changes:
            self.assertEqual(expected.count(old), 1, old)
            expected = expected.replace(old, new)
        self.assertEqual(after, expected)

    def decide_merge_2009(self):
        return self.ok(
            SLUG,
            "decide",
            "Merge #2009 now or after the next release?",
            "--options",
            "now",
            "after release",
            "--recommend",
            "after release",
            "--source",
            "#2009",
            "--date",
            "2026-11-18",
        )


class HelpTest(ProjectTest):
    def test_help_is_short_and_covers_every_subcommand(self):
        # An agent that has never seen the command reads only this.
        result = self.ok("--help")
        for command in ("log", "next", "decide", "decided", "waiting", "link", "show", "status"):
            self.assertRegex(result.stdout, rf"\n  project <slug> {command}\b")
        self.assertIn("\n  project new <slug>\n", result.stdout)
        self.assertIn("Status is Jamie's field. Only when he has said so.", result.stdout)
        self.assertIn("never writes `## Now`", result.stdout)
        self.assertLessEqual(len(result.stdout.splitlines()), 35)
        self.assertEqual(self.ok().stdout, result.stdout)
        self.assertEqual(self.ok(SLUG, "log", "--help").stdout, result.stdout)
        self.assertEqual(self.text(), NOTE)


class LogTest(ProjectTest):
    def test_log_writes_the_same_bytes_as_worklog_append_project(self):
        # Run each command on the same starting vault and compare both notes byte for byte.
        self.ok(SLUG, "log", *WHEN, "merged #34")
        by_project = (self.text(), self.daily().read_bytes())
        self.path.write_bytes(NOTE.encode())
        shutil.rmtree(self.vault / "daily")
        result = self.run_script("worklog-append", "--project", SLUG, *WHEN, "merged #34")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.text(), self.daily().read_bytes()), by_project)

    def test_log_adds_one_line_and_sets_moved(self):
        result = self.ok(SLUG, "log", *WHEN, "merged #34")
        self.assertIn("- 18 Nov 10:30: merged #34", result.stdout)
        self.assert_changes(
            NOTE,
            self.text(),
            ("moved: 2026-11-16", "moved: 2026-11-18"),
            ("## Log\n\n", "## Log\n\n- 18 Nov 10:30: merged #34\n"),
        )
        self.assertIn(f"10:30 - merged #34 ([[{SLUG}]])", self.daily().read_text())

    def test_log_refuses_bad_text_and_dates(self):
        for args in (
            ("line one\nline two",),
            ("an em dash — here",),
            ("  ",),
            ("fine", "--date", "18 Nov"),
            ("fine", "--time", "9am"),
        ):
            self.refused(SLUG, "log", *args)
        self.assertEqual(self.text(), NOTE)
        self.assertFalse((self.vault / "daily").exists())

    def test_failed_project_write_after_the_daily_entry_says_what_to_do_by_hand(self):
        # The one partial outcome: the daily note is written, then the project folder refuses.
        if os.geteuid() == 0:
            self.skipTest("root ignores directory permissions")
        self.ok(SLUG, "decide", "Ship it?", "--date", "2026-11-16")
        before = self.text()
        (self.vault / "projects").chmod(0o555)
        try:
            result = self.refused(SLUG, "decided", "1", *WHEN, "yes", code=2)
        finally:
            (self.vault / "projects").chmod(0o755)
        self.assertIn("Don't rerun", result.stderr)
        self.assertIn("tick decision 1 under ## Decisions", result.stderr)
        self.assertIn("- 18 Nov 10:30: decided: Ship it? Jamie: yes", result.stderr)
        self.assertEqual(self.text(), before)
        self.assertEqual(
            sorted(p.name for p in (self.vault / "projects").iterdir()), [f"{SLUG}.md"]
        )


class FieldTest(ProjectTest):
    def test_next_starting_with_a_hash_is_quoted_and_read_back(self):
        # Unquoted, YAML reads `next: #12 ...` as a comment and the value is lost.
        result = self.ok(SLUG, "next", "#12: merge once the checks are green")
        self.assertIn('next: "#12: merge once the checks are green"', result.stdout)
        self.assert_changes(
            NOTE,
            self.text(),
            ('next: "Merge #12"', 'next: "#12: merge once the checks are green"'),
        )
        listing = self.run_script("projects", "--today", "2026-11-18").stdout
        self.assertIn("    next: #12: merge once the checks are green\n", listing)

    def test_next_with_quotes_and_backslashes_round_trips(self):
        value = 'say "go" then run a\\b, it\'s fine'
        self.ok(SLUG, "next", value)
        self.assertIn('next: "say \\"go\\" then run a\\\\b, it\'s fine"\n', self.text())
        self.assertIn(f"    next: {value}\n", self.run_script("projects").stdout)

    def test_next_joins_unquoted_words_and_repeating_it_changes_nothing(self):
        self.ok(SLUG, "next", "Merge", "it")
        once = self.text()
        result = self.ok(SLUG, "next", "Merge it")
        self.assertIn("nothing changed", result.stdout)
        self.assertEqual(self.text(), once)

    def test_next_is_added_when_the_frontmatter_lacks_it(self):
        path = self.note("bare", "---\nstatus: active\n---\n## Log\n")
        self.ok("bare", "next", "Start")
        self.assertEqual(self.text(path), '---\nstatus: active\nnext: "Start"\n---\n## Log\n')

    def test_waiting_sets_and_clears(self):
        self.ok(SLUG, "waiting", "Casey's review of #2013")
        self.assert_changes(
            NOTE, self.text(), ('waiting_on: ""', 'waiting_on: "Casey\'s review of #2013"')
        )
        self.ok(SLUG, "waiting", "--clear")
        self.assertEqual(self.text(), NOTE)
        self.assertIn("either", self.refused(SLUG, "waiting").stderr)
        self.assertIn("either", self.refused(SLUG, "waiting", "x", "--clear").stderr)

    def test_status_changes_only_the_status_line(self):
        result = self.ok(SLUG, "status", "parked")
        self.assertIn("only if he said so", result.stdout)
        self.assert_changes(NOTE, self.text(), ("status: active", "status: parked"))
        self.assertIn("invalid choice", self.refused(SLUG, "status", "finished").stderr)

    def test_only_log_and_decide_set_moved(self):
        self.ok(SLUG, "next", "x")
        self.ok(SLUG, "waiting", "y")
        self.ok(SLUG, "link", "[z](https://example.com/z)")
        self.ok(SLUG, "status", "done")
        self.assertIn("moved: 2026-11-16\n", self.text())
        self.ok(SLUG, "decide", "Ship it?", "--date", "2026-11-17")
        self.assertIn("moved: 2026-11-17\n", self.text())
        self.ok(SLUG, "log", *WHEN, "shipped")
        self.assertIn("moved: 2026-11-18\n", self.text())

    def test_fields_it_cannot_parse_are_refused(self):
        # A value on several lines, or a key given twice, has no single line to replace.
        cases = {
            "block": NOTE.replace('next: "Merge #12"', "next: >-\n  Merge\n  #12"),
            "twice": NOTE.replace('next: "Merge #12"', 'next: "a"\nnext: "b"'),
            "open-quote": NOTE.replace('next: "Merge #12"', 'next: "Merge\n  #12"'),
            "no-frontmatter": NOTE.split("---\n", 2)[2],
            "crlf": NOTE.replace("\n", "\r\n"),
        }
        for slug, text in cases.items():
            path = self.note(slug, text)
            self.refused(slug, "next", "new value")
            self.assertEqual(self.text(path), text, slug)


class DecisionTest(ProjectTest):
    def test_decide_then_decided_round_trip(self):
        # Add a decision, see it in the listings, answer it, and see it gone from them.
        result = self.decide_merge_2009()
        self.assertIn("decision 1: Merge #2009", result.stdout)
        self.assert_changes(
            NOTE,
            self.text(),
            ("moved: 2026-11-16", "moved: 2026-11-18"),
            ("## Decisions\n\n", f"## Decisions\n\n{MERGE_2009}\n\n"),
        )
        self.assertFalse((self.vault / "daily").exists())
        listing = self.run_script("projects", "--today", "2026-11-18").stdout
        self.assertIn("1 decision open", listing.splitlines()[0])
        self.assertIn("[DECISIONS 1]", listing)
        decisions = self.run_script("projects", "--decisions", "--today", "2026-11-18").stdout
        self.assertIn(
            f"{SLUG}\n  1. Merge #2009 now or after the next release? Options:", decisions
        )

        decided = self.text()
        result = self.ok(SLUG, "decided", "1", *WHEN, 'Jamie: "after the release, not before"')
        self.assertIn("ticked decision 1", result.stdout)
        log_line = (
            "18 Nov 10:30: decided: Merge #2009 now or after the next release? "
            'Jamie: "after the release, not before"'
        )
        self.assert_changes(
            decided,
            self.text(),
            ("- [ ] Merge #2009", "- [x] Merge #2009"),
            ("## Log\n\n", f"## Log\n\n- {log_line}\n"),
        )
        self.assertIn(
            f'Jamie: "after the release, not before" ([[{SLUG}]])', self.daily().read_text()
        )
        listing = self.run_script("projects", "--today", "2026-11-18").stdout
        self.assertNotIn("DECISIONS", listing)
        decisions = self.run_script("projects", "--decisions", "--today", "2026-11-18").stdout
        self.assertEqual(decisions, "No open decisions as of Wed 18 Nov\n")

    def test_decide_with_only_a_question(self):
        self.ok(SLUG, "decide", "Confirm the six tracing defaults", "--date", "2026-11-18")
        self.assertIn("\n- [ ] Confirm the six tracing defaults. (18 Nov)\n", self.text())

    def test_same_question_twice_is_added_once(self):
        self.decide_merge_2009()
        once = self.text()
        result = self.ok(SLUG, "decide", "merge #2009 now or after the  next release?")
        self.assertIn("decision 1:", result.stdout)
        self.assertIn("nothing changed", result.stdout)
        self.assertEqual(self.text(), once)

    def test_ambiguous_decided_is_refused_and_names_the_candidates(self):
        self.decide_merge_2009()
        self.ok(SLUG, "decide", "Merge #2008 before the release?", "--date", "2026-11-18")
        before = self.text()
        result = self.refused(SLUG, "decided", "merge", *WHEN, "yes")
        self.assertIn("matches 2 open decisions, so it is ambiguous", result.stderr)
        self.assertIn("\n  1. Merge #2009", result.stderr)
        self.assertIn("\n  2. Merge #2008", result.stderr)
        self.assertEqual(self.text(), before)
        self.assertFalse((self.vault / "daily").exists())

        self.ok(SLUG, "decided", "#2008", *WHEN, "yes, go")
        self.assert_changes(
            before,
            self.text(),
            ("- [ ] Merge #2008", "- [x] Merge #2008"),
            (
                "## Log\n\n",
                "## Log\n\n"
                "- 18 Nov 10:30: decided: Merge #2008 before the release? Jamie: yes, go\n",
            ),
        )

    def test_a_number_keeps_meaning_the_same_decision_after_another_is_ticked(self):
        # Another agent answers decision 1 between this agent's listing and its `decided 2`.
        for question in ("First?", "Second?", "Third?"):
            self.ok(SLUG, "decide", question, "--date", "2026-11-18")
        self.ok(SLUG, "decided", "1", *WHEN, "yes")
        self.ok(SLUG, "decided", "2", *WHEN, "no")
        text = self.text()
        self.assertIn(
            "- [x] First? (18 Nov)\n- [x] Second? (18 Nov)\n- [ ] Third? (18 Nov)\n", text
        )
        decisions = self.run_script("projects", "--decisions").stdout
        self.assertIn("  3. Third? (18 Nov)", decisions)
        result = self.refused(SLUG, "decided", "1", *WHEN, "again")
        self.assertIn("decision 1 is already answered", result.stderr)
        self.assertEqual(self.text(), text)

    def test_decided_with_nothing_to_match_is_refused(self):
        self.assertIn("no open decisions", self.refused(SLUG, "decided", "1", "yes").stderr)
        self.decide_merge_2009()
        before = self.text()
        self.assertIn(
            "no open decision matches 'tracing'",
            self.refused(SLUG, "decided", "tracing", "y").stderr,
        )
        self.assertEqual(self.text(), before)
        self.assertFalse((self.vault / "daily").exists())

    def test_hand_written_decisions_are_read_and_placeholders_are_not(self):
        # Jamie fills the section in by hand, so the format is whatever he types.
        text = NOTE.replace(
            "## Decisions\n\n",
            "## Decisions\n\nSome context he wrote.\n- [ ] \n- [x] Old one\n"
            "* [ ] Park this until January?\n\n",
        )
        self.path.write_bytes(text.encode())
        decisions = self.run_script("projects", "--decisions").stdout
        self.assertIn("1 open decision in 1 project", decisions)
        self.assertIn("  2. Park this until January?", decisions)
        self.ok(SLUG, "decided", "January", *WHEN, "park it")
        self.assert_changes(
            text,
            self.text(),
            ("* [ ] Park this", "* [x] Park this"),
            ("moved: 2026-11-16", "moved: 2026-11-18"),
            (
                "## Log\n\n",
                "## Log\n\n- 18 Nov 10:30: decided: Park this until January? Jamie: park it\n",
            ),
        )


class MissingSectionTest(ProjectTest):
    def test_decide_creates_the_section_after_now(self):
        # An older note: no ## Decisions, and another section between Now and Log.
        text = NOTE.replace("## Decisions\n\n", "## Open questions\n\nWhy?\n\n")
        self.path.write_bytes(text.encode())
        self.decide_merge_2009()
        self.assert_changes(
            text,
            self.text(),
            ("moved: 2026-11-16", "moved: 2026-11-18"),
            ("## Open questions", f"## Decisions\n\n{MERGE_2009}\n\n## Open questions"),
        )

    def test_decide_creates_the_section_before_log_when_there_is_no_now(self):
        path = self.note(
            "no-now", "---\nmoved: 2026-11-18\n---\n## Done when\n\nX.\n\n## Log\n\n## Links\n"
        )
        self.ok("no-now", "decide", "Ship it?", "--date", "2026-11-18")
        self.assertEqual(
            self.text(path),
            "---\nmoved: 2026-11-18\n---\n## Done when\n\nX.\n\n## Decisions\n\n"
            "- [ ] Ship it? (18 Nov)\n\n## Log\n\n## Links\n",
        )

    def test_decide_and_link_on_a_note_with_no_sections(self):
        path = self.note("empty", "---\nmoved: 2026-11-18\n---\n")
        self.ok("empty", "decide", "Ship it?", "--date", "2026-11-18")
        self.ok("empty", "link", "[pr](https://example.com/1)")
        self.assertEqual(
            self.text(path),
            "---\nmoved: 2026-11-18\n---\n## Decisions\n\n- [ ] Ship it? (18 Nov)\n\n"
            "## Links\n\n- [pr](https://example.com/1)\n",
        )

    def test_sections_it_cannot_tell_apart_are_refused(self):
        # A command refuses when the section it writes is ambiguous, and any section is
        # ambiguous once a `## ` line sits in a code block.
        commands = {
            "decide": ("decide", "Ship it?"),
            "decided": ("decided", "1", "yes"),
            "link": ("link", "[a](https://example.com)"),
            "log": ("log", "did it"),
        }
        open_one = NOTE.replace("## Decisions\n\n", "## Decisions\n\n- [ ] Open?\n\n")
        cases = {
            "two-decisions": (
                open_one.replace("## Log\n", "## Decisions\n\n## Log\n"),
                ("decide", "decided"),
            ),
            "two-links": (open_one + "\n## Links\n", ("link",)),
            "two-logs": (open_one + "\n## Log\n", ("log", "decided")),
            "heading-in-code": (
                open_one.replace("Half built.", "```\n## Log\n```\n\nHalf built."),
                commands,
            ),
            "open-fence": (open_one.replace("Half built.", "```\nHalf built."), commands),
        }
        for slug, (text, refusing) in cases.items():
            path = self.note(slug, text)
            for command in refusing:
                result = self.refused(slug, *commands[command])
                self.assertIn("Nothing was written", result.stderr, (slug, command))
            self.assertEqual(self.text(path), text, slug)
        self.assertFalse((self.vault / "daily").exists())
        listing = self.run_script("projects", "--today", "2026-11-18").stdout
        self.assertIn("CHECK: 2 `## Decisions` headings", listing)
        self.assertIn("inside a code block", listing)


class LinkShowNewTest(ProjectTest):
    def test_link_appends_and_skips_an_exact_duplicate(self):
        self.ok(SLUG, "link", "[#2009](https://example.com/2009)")
        self.assert_changes(
            NOTE,
            self.text(),
            (
                "- [plan](https://example.com/plan)\n",
                "- [plan](https://example.com/plan)\n- [#2009](https://example.com/2009)\n",
            ),
        )
        once = self.text()
        for again in ("[#2009](https://example.com/2009)", "- [plan](https://example.com/plan)"):
            self.assertIn("nothing changed", self.ok(SLUG, "link", again).stdout)
        self.assertEqual(self.text(), once)

    def test_link_into_the_templates_empty_last_section(self):
        self.ok("new", "fresh")
        self.ok("fresh", "link", "plan: `~/plans/fresh.md`")
        self.assertEqual(
            self.text(self.vault / "projects" / "fresh.md"),
            NOTE_TEMPLATE + "\n- plan: `~/plans/fresh.md`\n",
        )

    def test_show_prints_the_note_as_it_is(self):
        self.assertEqual(self.ok(SLUG, "show").stdout, NOTE)
        self.assertEqual(self.ok(SLUG).stdout, NOTE)
        self.assertEqual(self.ok("show", SLUG).stdout, NOTE)

    def test_new_copies_the_template_and_refuses_an_existing_slug(self):
        result = self.ok("new", "fresh")
        path = self.vault / "projects" / "fresh.md"
        self.assertEqual(self.text(path), NOTE_TEMPLATE)
        self.assertIn('Ask Jamie for its "Done when"', result.stdout)
        self.assertIn("already exists", self.refused("new", SLUG).stderr)
        self.assertEqual(self.text(), NOTE)
        for slug in ("Fresh", "a--b", "../escape", "log", "new", ""):
            self.refused("new", slug)
        self.assertEqual(
            sorted(p.name for p in (self.vault / "projects").iterdir()), [f"{SLUG}.md", "fresh.md"]
        )

    def test_the_command_may_come_before_the_slug(self):
        self.ok("next", SLUG, "Merge it")
        self.assertIn('next: "Merge it"\n', self.text())


class SlugTest(ProjectTest):
    def test_unknown_slug_names_the_closest_and_the_active_ones(self):
        self.note("apps-refactor", NOTE)
        self.note("old-thing", NOTE.replace("status: active", "status: done"))
        for guess, closest in (
            ("example-projct", SLUG),
            ("apps", "apps-refactor"),
            ("old-thin", "old-thing (done)"),
        ):
            result = self.refused(guess, "log", "did a thing")
            self.assertIn(f"no project {guess!r}", result.stderr)
            self.assertIn(f"Closest: {closest}", result.stderr)
            self.assertIn(f"Active projects: apps-refactor, {SLUG}\n", result.stderr)
        self.assertIn("Closest: nothing close", self.refused("zzz", "show").stderr)
        self.assertEqual(self.text(), NOTE)
        self.assertFalse((self.vault / "daily").exists())

    def test_a_slug_cannot_leave_the_projects_folder(self):
        (self.vault / "escape.md").write_text(NOTE)
        for slug in ("../escape", "projects/../../escape", "Example-Project", "a/b"):
            result = self.refused(slug, "next", "x")
            self.assertIn("A slug is lowercase letters", result.stderr, slug)
        self.assertEqual((self.vault / "escape.md").read_text(), NOTE)

    def test_an_unknown_subcommand_is_refused(self):
        self.assertIn("unknown subcommand 'finish'", self.refused(SLUG, "finish").stderr)


class VaultRoutingTest(ProjectTest):
    # Project notes are work content; the personal vault syncs to non-work devices.

    def test_missing_work_vault_writes_nothing_with_or_without_the_marker(self):
        shutil.rmtree(self.vault)
        (self.personal / "projects").mkdir()
        (self.personal / "projects" / f"{SLUG}.md").write_text(NOTE)
        for marker in (False, True):
            if marker:
                (self.personal / ".work-vault-required").write_text("")
            for args in ((SLUG, "log", "x"), (SLUG, "next", "x"), ("new", "fresh"), (SLUG, "show")):
                self.assertIn("no work vault", self.refused(*args).stderr)
        self.assertEqual((self.personal / "projects" / f"{SLUG}.md").read_text(), NOTE)
        self.assertEqual(
            sorted(p.name for p in (self.personal / "projects").iterdir()), [f"{SLUG}.md"]
        )
        self.assertFalse((self.personal / "daily").exists())

    def test_a_work_vault_inside_the_personal_vault_is_refused(self):
        inside = self.personal / "work"
        shutil.copytree(self.vault, inside)
        env = dict(os.environ, WORKLOG_WORK_VAULT=str(inside), WORKLOG_VAULT=str(self.personal))
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "project"), SLUG, "next", "x"],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("inside the personal vault", result.stderr)
        self.assertEqual((inside / "projects" / f"{SLUG}.md").read_text(), NOTE)


class ConcurrencyTest(ProjectTest):
    def test_concurrent_writers_keep_every_change(self):
        # Sixteen terminals at once, every subcommand plus worklog-append, on one note.
        commands = [
            ("project", SLUG, "decide", f"Question {n}?", "--date", "2026-11-18") for n in range(4)
        ]
        commands += [
            ("project", SLUG, "link", f"[pr {n}](https://example.com/{n})") for n in range(4)
        ]
        commands += [("project", SLUG, "log", *WHEN, f"entry {n}") for n in range(4)]
        commands += [("worklog-append", "--project", SLUG, *WHEN, f"append {n}") for n in range(2)]
        commands += [("project", SLUG, "next", "Ship it"), ("project", SLUG, "waiting", "Casey")]
        env = dict(os.environ, WORKLOG_WORK_VAULT=str(self.vault), WORKLOG_VAULT=str(self.personal))
        runs = [
            subprocess.Popen(
                [sys.executable, str(SCRIPTS / name), *args],
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
            )
            for name, *args in commands
        ]
        for run in runs:
            _, error = run.communicate(timeout=30)
            self.assertEqual(run.returncode, 0, error)

        text = self.text()
        daily = self.daily().read_text()
        for n in range(4):
            self.assertEqual(text.count(f"- [ ] Question {n}? (18 Nov)\n"), 1)
            self.assertEqual(text.count(f"- [pr {n}](https://example.com/{n})\n"), 1)
            self.assertEqual(text.count(f"- 18 Nov 10:30: entry {n}\n"), 1)
            self.assertIn(f"10:30 - entry {n} ([[{SLUG}]])", daily)
        for n in range(2):
            self.assertEqual(text.count(f"- 18 Nov 10:30: append {n}\n"), 1)
        self.assertIn('next: "Ship it"\nwaiting_on: "Casey"\nmoved: 2026-11-18\n', text)
        # Everything the writers must not touch is as it was, and no temp file is left.
        head = text[: text.index("next:")]
        self.assertEqual(head, NOTE[: NOTE.index("next:")])
        self.assertEqual(
            text[text.index("## Done when") : text.index("## Decisions")],
            NOTE[NOTE.index("## Done when") : NOTE.index("## Decisions")],
        )
        self.assertEqual(
            sorted(p.name for p in (self.vault / "projects").iterdir()), [f"{SLUG}.md"]
        )

    def test_every_writing_subcommand_waits_for_the_vault_lock(self):
        # Hold the lock worklog-append uses: no command may write until it is released.
        commands = {
            "next": ("next", "Ship it"),
            "waiting": ("waiting", "Casey"),
            "status": ("status", "parked"),
            "link": ("link", "[pr](https://example.com/1)"),
            "decide": ("decide", "Ship it?"),
            "log": ("log", *WHEN, "did it"),
        }
        env = dict(os.environ, WORKLOG_WORK_VAULT=str(self.vault), WORKLOG_VAULT=str(self.personal))
        with open(self.vault / ".worklog-append.lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            runs = {
                name: subprocess.Popen(
                    [sys.executable, str(SCRIPTS / "project"), SLUG, *args],
                    env=env,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                    text=True,
                )
                for name, args in commands.items()
            }
            with self.assertRaises(subprocess.TimeoutExpired):
                runs["next"].wait(timeout=0.5)
            for name, run in runs.items():
                self.assertIsNone(run.poll(), name)
            self.assertEqual(self.text(), NOTE)
            self.assertFalse((self.vault / "daily").exists())
        for name, run in runs.items():
            _, error = run.communicate(timeout=30)
            self.assertEqual(run.returncode, 0, (name, error))
        text = self.text()
        for expected in (
            'next: "Ship it"\n',
            'waiting_on: "Casey"\n',
            "status: parked\n",
            "- [pr](https://example.com/1)\n",
            "- [ ] Ship it? (",
            "- 18 Nov 10:30: did it\n",
        ):
            self.assertIn(expected, text)


class ProtectedPartsTest(ProjectTest):
    # The parts of a note that are Jamie's or /start-day's, driven through the module.

    @classmethod
    def setUpClass(cls):
        cls.project = load_script("project")

    def test_every_subcommand_leaves_the_protected_parts_alone(self):
        self.decide_merge_2009()
        self.ok(SLUG, "decided", "1", *WHEN, "after")
        self.ok(SLUG, "log", *WHEN, "did it")
        self.ok(SLUG, "next", "x")
        self.ok(SLUG, "waiting", "y")
        self.ok(SLUG, "link", "[z](https://example.com/z)")
        keys = self.project.PROTECTED_KEYS
        self.assertEqual(
            self.project.protected_parts(self.text(), keys),
            self.project.protected_parts(NOTE, keys),
        )
        self.assertEqual(len(self.project.protected_parts(NOTE, keys)), 6)

    def test_an_edit_that_reaches_a_protected_part_is_stopped_before_the_write(self):
        # Each render here is a bug the guard must catch: nothing may reach the disk.
        bugs = {
            "now": lambda note: note.replace("Half built.", "Rewritten."),
            "done-when": lambda note: note.replace("and Jamie says so", "probably"),
            "priority": lambda note: note.replace("priority: P1", "priority: P3"),
            "people": lambda note: note.replace("  - Grace\n", ""),
            "status": lambda note: self.project.set_field(note, "status", "done"),
        }
        for name, render in bugs.items():
            with self.assertRaises(SystemExit, msg=name) as stopped:
                with mock.patch("sys.stderr"):
                    self.project.edit_note(self.vault, self.path, render)
            self.assertEqual(stopped.exception.code, self.project.EXIT_BUG, name)
            self.assertEqual(self.text(), NOTE, name)
        self.project.edit_note(self.vault, self.path, bugs["status"], status_may_change=True)
        self.assertIn("status: done\n", self.text())

    def test_a_note_saved_in_obsidian_mid_run_keeps_both_changes(self):
        # Jamie saves the note between the read and the write; the edit is made again on his text.
        saved = NOTE.replace("Half built.", "Jamie typed this.")

        def render(note):
            if self.text() == NOTE:
                self.path.write_bytes(saved.encode())
            return self.project.set_field(note, "next", '"Ship it"')

        self.project.edit_note(self.vault, self.path, render)
        self.assertEqual(self.text(), saved.replace('next: "Merge #12"', 'next: "Ship it"'))

    def test_a_write_that_fails_leaves_the_note_and_no_temp_file(self):
        # The rename fails after the temp file is written: the note must be whole and alone.
        with mock.patch("os.replace", side_effect=OSError("disk full")), mock.patch("sys.stderr"):
            with self.assertRaises(SystemExit) as stopped:
                self.project.edit_note(
                    self.vault, self.path, lambda note: self.project.set_field(note, "next", '"x"')
                )
        self.assertEqual(stopped.exception.code, 1)
        self.assertEqual(self.text(), NOTE)
        self.assertEqual(sorted(p.name for p in self.path.parent.iterdir()), [f"{SLUG}.md"])

    def test_a_decision_that_changed_before_the_write_is_not_ticked(self):
        text = NOTE.replace("## Decisions\n\n", "## Decisions\n\n- [ ] First?\n- [ ] Second?\n\n")
        first, second = self.project.note_decisions(text)
        self.assertIn("- [x] Second?", self.project.tick_decision(text, second))
        for changed in (
            text.replace("- [ ] Second?", "- [x] Second?"),
            text.replace("- [ ] Second?", "- [ ] Second, reworded?"),
            text.replace("- [ ] First?\n", ""),
        ):
            with self.assertRaises(ValueError):
                self.project.tick_decision(changed, second)


class ProjectsDecisionsTest(ProjectTest):
    def test_counts_flags_and_grouping(self):
        two = NOTE.replace("## Decisions\n\n", "## Decisions\n\n- [ ] A?\n- [x] B?\n- [ ] C?\n\n")
        self.path.write_bytes(two.replace("priority: P1", "priority: P2").encode())
        self.note("urgent", NOTE.replace("## Decisions\n\n", "## Decisions\n\n- [ ] D?\n\n"))
        self.note("quiet", NOTE)
        self.note("parked-one", two.replace("status: active", "status: parked"))
        listing = self.run_script("projects", "--today", "2026-11-18").stdout
        self.assertTrue(
            listing.splitlines()[0].endswith("3 decisions open"), listing.splitlines()[0]
        )
        self.assertRegex(listing, rf"{SLUG}  .*\[DECISIONS 2\]")
        self.assertRegex(listing, r"urgent  .*\[DECISIONS 1\]")
        self.assertNotRegex(listing, r"quiet  .*DECISIONS")

        decisions = self.run_script("projects", "--decisions", "--today", "2026-11-18").stdout
        self.assertTrue(decisions.startswith("3 open decisions in 2 projects as of Wed 18 Nov\n\n"))
        self.assertIn(f"urgent\n  1. D?\n\n{SLUG}\n  1. A?\n  3. C?\n\n", decisions)
        self.assertNotIn("parked-one", decisions)
        self.assertNotIn("quiet", decisions)
        self.assertIn("project <slug> decided <number>", decisions)
        everything = self.run_script("projects", "--decisions", "--all").stdout
        self.assertIn("parked-one  [parked]\n  1. A?\n  3. C?", everything)

    def test_a_writers_temp_file_is_not_a_project(self):
        (self.vault / "projects" / ".worklog-abc123.md").write_text(NOTE)
        self.assertEqual(self.run_script("projects", "--slugs").stdout, f"{SLUG}\n")


if __name__ == "__main__":
    unittest.main()
