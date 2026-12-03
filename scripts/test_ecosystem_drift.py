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

    def test_exclusion_wins_by_name_or_github_identity_before_lookup(self):
        excluded = [git_repo("private")]
        renamed = dict(git_repo("alias"), gh="ORG/PRIVATE")
        name_match = dict(git_repo("PRIVATE"), gh="org/somewhere-else")
        _, urls = self.report(
            [renamed, name_match, git_repo("ok")], [[]], excluded
        )
        self.assertEqual(urls, ["https://api.github.com/repos/org/ok/tags"])
