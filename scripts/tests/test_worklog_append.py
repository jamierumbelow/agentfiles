"""Tests for scripts/worklog-append and scripts/projects.

Each test builds a throwaway work vault and personal vault in a temp
directory, runs the real script against them through WORKLOG_WORK_VAULT and
WORKLOG_VAULT, and checks the files it leaves behind.

Run: python3 -m unittest discover -s scripts/tests
"""

import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
TEMPLATE = "\n## Todos\n\n- [ ] \n\n## Worklog\n\n{{time}} - "

PROJECT = textwrap.dedent(
    """\
    ---
    status: active
    priority: P1
    due: 2026-11-20
    people: [Ada, Grace]
    next: "Merge #12"
    moved: 2026-11-16
    ---
    ## Done when

    The thing works.

    ## Log

    - 16 Nov 09:00: first entry

    ## Links
    """
)


class VaultTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        # self.vault is the work vault, the default target for both scripts.
        self.vault = Path(self.directory.name) / "work-vault"
        self.personal = Path(self.directory.name) / "vault"
        for vault in (self.vault, self.personal):
            (vault / "templates").mkdir(parents=True)
            (vault / "templates" / "daily.md").write_text(TEMPLATE)
        (self.vault / "projects").mkdir()

    def tearDown(self):
        self.directory.cleanup()

    def run_script(self, name, *args):
        env = dict(os.environ, WORKLOG_WORK_VAULT=str(self.vault), WORKLOG_VAULT=str(self.personal))
        return subprocess.run(
            [sys.executable, str(SCRIPTS / name), *args],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

    def daily(self, day="2026-11-18", vault=None):
        vault = vault or self.vault
        return vault / "daily" / day[:4] / day[5:7] / f"{day}.md"

    def project(self, slug="example-project", text=PROJECT):
        path = self.vault / "projects" / f"{slug}.md"
        path.write_text(text)
        return path


class VaultRoutingTest(VaultTest):
    # Work entries must never reach the personal vault, which syncs to
    # non-work devices; these tests drive each routing rule through the CLI.

    def test_default_goes_to_work_vault_only(self):
        result = self.run_script("worklog-append", "--date", "2026-11-18", "--time", "09:00", "work")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("\n09:00 - work\n", self.daily().read_text())
        self.assertFalse(self.daily(vault=self.personal).exists())

    def test_personal_flag_goes_to_personal_vault_only(self):
        result = self.run_script(
            "worklog-append", "--personal", "--date", "2026-11-18", "--time", "09:00", "life",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("\n09:00 - life\n", self.daily(vault=self.personal).read_text())
        self.assertFalse(self.daily().exists())

    def test_personal_with_project_writes_nothing(self):
        path = self.project()
        result = self.run_script(
            "worklog-append", "--personal", "--project", "example-project", "text",
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("can't go with --personal", result.stderr)
        self.assertEqual(path.read_text(), PROJECT)
        self.assertFalse((self.personal / "daily").exists())
        self.assertFalse((self.vault / "daily").exists())

    def test_missing_work_vault_falls_back_without_marker(self):
        # A machine that never had a work vault keeps logging to its personal vault.
        shutil.rmtree(self.vault)
        result = self.run_script("worklog-append", "--date", "2026-11-18", "--time", "09:00", "hi")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("\n09:00 - hi\n", self.daily(vault=self.personal).read_text())

    def test_missing_work_vault_with_marker_writes_nothing(self):
        # On the work machine the marker turns a missing work vault into an error.
        shutil.rmtree(self.vault)
        (self.personal / ".work-vault-required").write_text("")
        result = self.run_script("worklog-append", "--date", "2026-11-18", "--time", "09:00", "hi")
        self.assertEqual(result.returncode, 1)
        self.assertIn("won't fall back", result.stderr)
        self.assertFalse((self.personal / "daily").exists())

    def test_marker_does_not_block_personal_entries(self):
        shutil.rmtree(self.vault)
        (self.personal / ".work-vault-required").write_text("")
        result = self.run_script(
            "worklog-append", "--personal", "--date", "2026-11-18", "--time", "09:00", "life",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("\n09:00 - life\n", self.daily(vault=self.personal).read_text())


class WorklogAppendTest(VaultTest):
    def test_plain_entry_fills_template_stub(self):
        # Without --project the script behaves as before: one line, no link.
        result = self.run_script("worklog-append", "--date", "2026-11-18", "--time", "09:00", "hello")
        self.assertEqual(result.returncode, 0, result.stderr)
        text = self.daily().read_text()
        self.assertIn("\n09:00 - hello\n", text)
        self.assertNotIn("09:00 - \n", text)

    def test_project_entry_goes_to_both_notes(self):
        path = self.project()
        result = self.run_script(
            "worklog-append", "--date", "2026-11-18", "--time", "10:30",
            "--project", "example-project", "merged #34",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("10:30 - merged #34 ([[example-project]])", self.daily().read_text())
        note = path.read_text()
        self.assertIn("moved: 2026-11-18\n", note)
        self.assertNotIn("moved: 2026-11-16", note)
        # Newest first, above the earlier entry, and nothing else in the note changed.
        self.assertIn("## Log\n\n- 18 Nov 10:30: merged #34\n- 16 Nov 09:00: first entry\n", note)
        self.assertEqual(note.replace("- 18 Nov 10:30: merged #34\n", "").replace(
            "moved: 2026-11-18", "moved: 2026-11-16"), PROJECT)

    def test_backfill_never_moves_moved_backwards(self):
        path = self.project()
        result = self.run_script(
            "worklog-append", "--date", "2026-11-10", "--time", "08:00",
            "--project", "example-project", "old news",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        note = path.read_text()
        self.assertIn("moved: 2026-11-16\n", note)
        self.assertIn("- 10 Nov 08:00: old news\n", note)

    def test_unknown_project_writes_nothing(self):
        self.project()
        result = self.run_script("worklog-append", "--project", "nope", "text")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Known projects: example-project", result.stderr)
        self.assertFalse(self.daily().parent.exists())

    def test_slug_cannot_leave_projects_folder(self):
        (self.vault / "escape.md").write_text("---\n---\n")
        for slug in ("../escape", "Deploy", "a--b", "a/b", ""):
            result = self.run_script("worklog-append", "--project", slug, "text")
            self.assertEqual(result.returncode, 1, slug)
            self.assertIn("a slug is lowercase", result.stderr, slug)
        self.assertEqual((self.vault / "escape.md").read_text(), "---\n---\n")

    def test_project_without_frontmatter_writes_nothing(self):
        path = self.project(text="## Log\n")
        result = self.run_script("worklog-append", "--project", "example-project", "text")
        self.assertEqual(result.returncode, 1)
        self.assertIn("no frontmatter", result.stderr)
        self.assertEqual(path.read_text(), "## Log\n")
        self.assertFalse(self.daily().parent.exists())

    def test_missing_log_section_and_moved_key_are_added(self):
        path = self.project(text="---\nstatus: active\n---\n## Done when\n\nX.\n")
        result = self.run_script(
            "worklog-append", "--date", "2026-11-18", "--time", "11:00",
            "--project", "example-project", "started",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            path.read_text(),
            "---\nstatus: active\nmoved: 2026-11-18\n---\n## Done when\n\nX.\n\n## Log\n\n"
            "- 18 Nov 11:00: started\n",
        )

    def test_empty_log_section_and_block_list_frontmatter(self):
        # Obsidian rewrites list properties as block lists; they must survive.
        text = "---\npeople:\n  - Ada\n  - Grace\nmoved:\n---\n## Log\n\n## Links\n"
        path = self.project(text=text)
        result = self.run_script(
            "worklog-append", "--date", "2026-11-18", "--time", "11:00",
            "--project", "example-project", "started",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            path.read_text(),
            "---\npeople:\n  - Ada\n  - Grace\nmoved: 2026-11-18\n---\n## Log\n\n"
            "- 18 Nov 11:00: started\n\n## Links\n",
        )

    def test_same_project_line_twice_is_logged_once(self):
        path = self.project()
        args = ("--date", "2026-11-18", "--time", "10:30", "--project", "example-project", "x")
        self.assertEqual(self.run_script("worklog-append", *args).returncode, 0)
        self.assertEqual(self.run_script("worklog-append", *args).returncode, 0)
        self.assertEqual(path.read_text().count("- 18 Nov 10:30: x\n"), 1)

    def test_concurrent_appends_keep_every_line(self):
        # Twelve agents logging to the same project at once lose nothing.
        path = self.project()
        env = dict(os.environ, WORKLOG_WORK_VAULT=str(self.vault), WORKLOG_VAULT=str(self.personal))
        runs = [
            subprocess.Popen(
                [sys.executable, str(SCRIPTS / "worklog-append"), "--date", "2026-11-18",
                 "--time", "12:00", "--project", "example-project", f"entry {n}"],
                env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
            )
            for n in range(12)
        ]
        for run in runs:
            _, error = run.communicate(timeout=30)
            self.assertEqual(run.returncode, 0, error)
        daily = self.daily().read_text()
        note = path.read_text()
        for n in range(12):
            self.assertIn(f"12:00 - entry {n} ([[example-project]])", daily)
            self.assertIn(f"- 18 Nov 12:00: entry {n}\n", note)


class ProjectsTest(VaultTest):
    def note(self, slug, **fields):
        lines = ["---"] + [f"{k}: {v}" for k, v in fields.items()] + ["---", "## Log", ""]
        self.project(slug, "\n".join(lines))

    def test_order_and_flags(self):
        self.note("later", status="active", priority="P2", moved="2026-11-18")
        self.note("urgent", status="active", priority="P1", due="2026-11-20", moved="2026-11-18")
        self.note("overdue", status="active", priority="P1", due="2026-11-17", moved="2026-11-18")
        self.note("parked-one", status="parked", priority="P1")
        self.note("idea", status="someday")
        result = self.run_script("projects", "--today", "2026-11-18")
        self.assertEqual(result.returncode, 0, result.stderr)
        out = result.stdout
        self.assertTrue(out.startswith("3 active projects as of Wed 18 Nov: 1 overdue, 1 due soon"))
        self.assertLess(out.index("overdue"), out.index("urgent"))
        self.assertLess(out.index("urgent"), out.index("later"))
        self.assertNotIn("parked-one", out)
        self.assertNotIn("idea", out)
        self.assertIn("[OVERDUE]", out)
        self.assertIn("[DUE SOON]", out)
        everything = self.run_script("projects", "--all", "--today", "2026-11-18").stdout
        self.assertIn("parked-one  [parked]", everything)
        self.assertIn("idea  [someday]", everything)
        self.assertNotIn("CHECK", everything)

    def test_stale_counts_working_days(self):
        # Moved Friday: not stale on Monday (1 working day), stale on Tuesday (2).
        self.note("weekend", status="active", moved="2026-11-13")
        monday = self.run_script("projects", "--today", "2026-11-16").stdout
        tuesday = self.run_script("projects", "--today", "2026-11-17").stdout
        self.assertNotIn("[STALE]", monday)
        self.assertIn("[STALE]", tuesday)

    def test_never_moved_is_stale_and_bad_values_are_reported(self):
        self.note("fresh", status="active")
        self.note("broken", status="activ", due="next week")
        self.project("no-frontmatter", "## Log\n")
        out = self.run_script("projects", "--all", "--today", "2026-11-18").stdout
        self.assertIn("moved never  [STALE]", out)
        self.assertIn("CHECK: unknown status 'activ'", out)
        self.assertIn("CHECK: due 'next week' is not YYYY-MM-DD", out)
        self.assertIn("CHECK: no frontmatter", out)

    def test_slugs_and_block_lists(self):
        self.project("alpha", '---\nstatus: active\nnext: "Merge #12: tidy up"\n'
                     "people:\n  - Lin\n  - 'Sam (Vendor)'\nwaiting_on: Vendor\n---\n")
        self.note("beta", status="done")
        self.assertEqual(self.run_script("projects", "--slugs").stdout, "alpha\n")
        out = self.run_script("projects", "--today", "2026-11-18").stdout
        self.assertIn("next: Merge #12: tidy up", out)
        self.assertIn("people: Lin, Sam (Vendor)", out)
        self.assertIn("waiting on: Vendor", out)


if __name__ == "__main__":
    unittest.main()
