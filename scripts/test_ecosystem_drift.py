"""Offline tests for the advisory drift report's evidence and exclusion rules."""

import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "ecosystem_drift", Path(__file__).with_name("ecosystem-drift.py")
)
drift = importlib.util.module_from_spec(spec)
spec.loader.exec_module(drift)


def git_repo(name, pin=None):
    return {"name": name, "gh": "org/" + name, "automation": "report-only",
            "version_source": "git-tag", "pinned_version": pin}


class DriftReportTest(unittest.TestCase):
    def report(self, repos, responses, excluded=()):
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "ecosystem.json"
            manifest.write_text(json.dumps({"repos": repos, "excluded": excluded}))
            output = io.StringIO()
            with (
                patch.object(drift, "MANIFEST", manifest),
                patch.dict(drift.os.environ, {}, clear=True),
                patch.object(drift, "_get_json", side_effect=responses) as get,
                redirect_stdout(output),
            ):
                try:
                    result = drift.main()
                except SystemExit as exit_status:
                    result = exit_status.code
                self.assertEqual(result, 0)
            return output.getvalue(), [call.args[0] for call in get.call_args_list]

    def test_absent_release_requires_successful_empty_tag_list(self):
        for failure in (OSError("offline"), {}, [{"message": "rate limit"}], [None]):
            with self.subTest(failure=failure):
                report, _ = self.report(
                    [git_repo("offline"), git_repo("empty")], [failure, []]
                )
                rows = [line for line in report.splitlines() if line.startswith("| ")]
                self.assertIn("unverifiable", rows[1])
                self.assertNotIn("untagged", rows[1])
                self.assertIn("no upstream tag", rows[2])

    def test_version_equality_uses_observed_values(self):
        repos = [git_repo("same", "1.0.0"), git_repo("ahead", "v3.0.0"), git_repo("new")]
        report, _ = self.report(repos, [[{"name": "v1.0.0"}]] * 3)
        self.assertIn("| current |", report)
        self.assertIn("| pin differs |", report)
        self.assertIn("| unpinned |", report)
        self.assertNotIn("BEHIND", report)

    def test_bad_npm_response_is_unverifiable(self):
        repo = dict(git_repo("pkg"), version_source="npm", package="@org/pkg")
        for response in ({}, {"version": None}, []):
            with self.subTest(response=response):
                report, _ = self.report([repo], [response])
                self.assertIn("unverifiable", report)

    def test_npm_behavior_is_independent_of_git_tag_absence(self):
        repos = [dict(git_repo(name, pin), version_source="npm", package="@org/pkg")
                 for name, pin in [("no-pin", None), ("current", "1"), ("different", "2"), ("offline", None)]]
        report, urls = self.report(repos, [{"version": "1"}] * 3 + [TimeoutError()])
        rows = [line for line in report.splitlines() if line.startswith("| ")][1:]
        for row, label in zip(rows, ["unpinned", "current", "pin differs", "unverifiable"], strict=True):
            self.assertIn(label, row)
            self.assertNotIn("no upstream tag", row)
        self.assertEqual(urls, ["https://registry.npmjs.org/@org/pkg/latest"] * 4)

    def test_each_listed_npm_package_gets_its_own_row(self):
        repo = dict(git_repo("mono", "v1.0.0"), npm_packages=["@org/a", "@org/b", "@org/c", "@org/d"],
                    npm_pinned_versions={"@org/a": "1.0.0", "@org/b": "1.0.0", "@org/d": "3.0.0"})
        report, urls = self.report(
            [repo], [[{"name": "v1.0.0"}], {"version": "1.0.0"}, {"version": "1.1.0"},
                     {"version": "2.0.0"}, OSError("offline")]
        )
        rows = [line for line in report.splitlines() if line.startswith("| ")][1:]
        expected = [("| mono |", "current"), ("mono › @org/a | npm | 1.0.0 |", "current"),
                    ("mono › @org/b | npm | 1.0.0 |", "pin differs"),
                    ("mono › @org/c | npm | None |", "unpinned"),
                    ("mono › @org/d | npm | 3.0.0 |", "unverifiable (OSError)")]
        for row, (prefix, label) in zip(rows, expected, strict=True):
            self.assertIn(prefix, row)
            self.assertIn(label, row)
        self.assertIn("differing pins: **1**", report)
        self.assertEqual(urls[1:], [f"https://registry.npmjs.org/@org/{p}/latest" for p in "abcd"])

    def test_excluded_repository_packages_are_not_looked_up(self):
        repo = dict(git_repo("private"), npm_packages=["@org/secret"])
        _, urls = self.report([repo], [], [git_repo("private")])
        self.assertEqual(urls, [])

    def test_exclusion_wins_by_name_or_github_identity_before_lookup(self):
        excluded = [git_repo("private")]
        renamed = dict(git_repo("alias"), gh="ORG/PRIVATE")
        name_match = dict(git_repo("PRIVATE"), gh="org/somewhere-else")
        _, urls = self.report(
            [renamed, name_match, git_repo("ok")], [[]], excluded
        )
        self.assertEqual(urls, ["https://api.github.com/repos/org/ok/tags"])
