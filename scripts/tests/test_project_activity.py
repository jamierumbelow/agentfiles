"""Tests for scripts/project-activity's transcript summary and date handling.

Run: python3 -m unittest discover -s scripts/tests
"""

import datetime as dt
import importlib.machinery
import importlib.util
import json
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "project-activity"
loader = importlib.machinery.SourceFileLoader("project_activity", str(SCRIPT))
spec = importlib.util.spec_from_loader("project_activity", loader)
activity = importlib.util.module_from_spec(spec)
loader.exec_module(activity)


def lines(*entries):
    return [json.dumps(entry) for entry in entries]


def user(content, **extra):
    return {"type": "user", "cwd": "/repo", "message": {"role": "user", "content": content}, **extra}


def assistant(text, **extra):
    return {"type": "assistant", "message": {"role": "assistant",
            "content": [{"type": "text", "text": text}]}, **extra}


class SummariseTranscriptTest(unittest.TestCase):
    def test_first_prompt_and_last_reply(self):
        summary = activity.summarise_transcript(lines(
            user("fix the recon re-run"),
            assistant("looking"),
            user([{"type": "tool_result", "content": "ok"}]),
            user("and open a PR"),
            assistant("Opened #12."),
        ))
        self.assertEqual(summary["prompt"], "fix the recon re-run")
        self.assertEqual(summary["reply"], "Opened #12.")
        self.assertEqual(summary["turns"], 2)
        self.assertEqual(summary["workspace"], "/repo")

    def test_slash_command_keeps_its_arguments(self):
        summary = activity.summarise_transcript(lines(
            user("<command-message>pstack:poteto-mode</command-message>"
                 "<command-args>delete the v2gd-live optimiser</command-args>"),
        ))
        self.assertEqual(summary["prompt"], "delete the v2gd-live optimiser")

    def test_harness_plumbing_and_sidechains_are_not_prompts(self):
        summary = activity.summarise_transcript(lines(
            user("<command-message>start-day</command-message><command-name>/start-day</command-name>"),
            user("<system-reminder>context</system-reminder>"),
            user("[Request interrupted by user]"),
            user("subagent brief", isSidechain=True),
            user("the real ask"),
        ))
        self.assertEqual(summary["prompt"], "the real ask")
        self.assertEqual(summary["turns"], 1)

    def test_codex_payloads(self):
        summary = activity.summarise_transcript(lines(
            {"type": "response_item", "payload": {"type": "message", "role": "user", "cwd": "/c",
             "content": [{"type": "input_text", "text": "<environment_context>x</environment_context>"}]}},
            {"type": "response_item", "payload": {"type": "message", "role": "user",
             "content": [{"type": "input_text", "text": "bump grype"}]}},
            {"type": "response_item", "payload": {"type": "message", "role": "assistant",
             "content": [{"type": "output_text", "text": "Bumped."}]}},
        ))
        self.assertEqual(summary["prompt"], "bump grype")
        self.assertEqual(summary["reply"], "Bumped.")

    def test_bad_lines_are_skipped(self):
        summary = activity.summarise_transcript(["not json", "[1, 2]", json.dumps(user("ok"))])
        self.assertEqual(summary["prompt"], "ok")

    def test_long_text_is_cut(self):
        summary = activity.summarise_transcript(lines(user("x" * 1000), assistant("y" * 1000)))
        self.assertEqual(len(summary["prompt"]), activity.PROMPT_CHARS_MAX)
        self.assertEqual(len(summary["reply"]), activity.REPLY_CHARS_MAX)


class PreviousWorkingDayTest(unittest.TestCase):
    def test_monday_goes_back_to_friday(self):
        self.assertEqual(activity.previous_working_day(dt.date(2026, 11, 23)), dt.date(2026, 11, 20))

    def test_midweek_goes_back_one_day(self):
        self.assertEqual(activity.previous_working_day(dt.date(2026, 11, 19)), dt.date(2026, 11, 18))


if __name__ == "__main__":
    unittest.main()
