"""Tests for dolt_ref_guard.py. No network: git and HTTP are injected."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location("dolt_ref_guard", Path(__file__).with_name("dolt_ref_guard.py"))
guard = importlib.util.module_from_spec(_SPEC)
assert _SPEC.loader is not None
_SPEC.loader.exec_module(guard)

SHA = "0" * 40
CLEAN = f"{SHA}\tHEAD\n{SHA}\trefs/heads/main\n{SHA}\trefs/tags/v1.0.0\n"
DIRTY = CLEAN + f"{SHA}\trefs/dolt/data\n{SHA}\trefs/heads/__dolt_remote_info__\n"


def fake_ls_remote(table: dict[str, tuple[int, str]]):
    def run(url: str) -> tuple[int, str]:
        return table.get(url, (0, CLEAN))

    return run


class DoltRefsTest(unittest.TestCase):
    def test_finds_data_ref_and_remote_info_branch(self):
        self.assertEqual(guard.dolt_refs(DIRTY), ["refs/dolt/data", "refs/heads/__dolt_remote_info__"])

    def test_ordinary_refs_are_clean(self):
        self.assertEqual(guard.dolt_refs(CLEAN), [])

    def test_similar_branch_names_are_not_matched(self):
        out = f"{SHA}\trefs/heads/__dolt_remote_info__-old\n{SHA}\trefs/heads/dolt/data\n"
        self.assertEqual(guard.dolt_refs(out), [])


class ScanRepoTest(unittest.TestCase):
    def test_unreadable_repo_is_unverified_not_clean(self):
        result = guard.scan_repo("o/r", fake_ls_remote({"https://github.com/o/r.git": (128, "")}))
        self.assertEqual(result["status"], "unverified")

    def test_dirty_repo_lists_refs(self):
        result = guard.scan_repo("o/r", fake_ls_remote({"https://github.com/o/r.git": (0, DIRTY)}))
        self.assertEqual(result["status"], "dolt-refs-present")
        self.assertEqual(len(result["dolt_refs"]), 2)


class RemoteTest(unittest.TestCase):
    URL = "https://doltremoteapi.dolthub.com/owner/store"

    def test_dolthub_200_is_publicly_readable(self):
        seen = []
        result = guard.check_remote(self.URL, lambda u: seen.append(u) or 200, fake_ls_remote({}))
        self.assertEqual(result["status"], "publicly-readable")
        self.assertEqual(seen, ["https://www.dolthub.com/api/v1alpha1/owner/store"])

    def test_dolthub_error_status_is_refused(self):
        for status in (400, 401, 403, 404):
            self.assertEqual(guard.check_remote(self.URL, lambda u, s=status: s, fake_ls_remote({}))["status"], "refused")

    def test_dolthub_network_failure_is_unverified(self):
        self.assertEqual(guard.check_remote(self.URL, lambda u: 0, fake_ls_remote({}))["status"], "unverified")

    def test_report_names_host_not_path(self):
        result = guard.check_remote(self.URL, lambda u: 200, fake_ls_remote({}))
        self.assertNotIn("owner", json.dumps(result))
        self.assertNotIn("store", json.dumps(result))

    def test_git_remote_uses_anonymous_ls_remote(self):
        url = "https://git.example.invalid/x.git"
        self.assertEqual(guard.check_remote(url, lambda u: 500, fake_ls_remote({url: (0, CLEAN)}))["status"], "publicly-readable")
        self.assertEqual(guard.check_remote(url, lambda u: 500, fake_ls_remote({url: (128, "")}))["status"], "refused")


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.repos = ["u/umbrella", "o/a", "o/b"]

    def test_all_clean_and_remote_refused_passes(self):
        report = guard.build_report(self.repos, "https://doltremoteapi.dolthub.com/o/s", fake_ls_remote({}), lambda u: 404)
        self.assertTrue(report["pass"])
        self.assertEqual(report["findings"], [])

    def test_unchecked_remote_does_not_pass(self):
        report = guard.build_report(self.repos, None, fake_ls_remote({}), lambda u: 404)
        self.assertFalse(report["pass"])
        self.assertIn("beads remote: not-checked", report["findings"])

    def test_any_dirty_repo_fails(self):
        table = {"https://github.com/o/b.git": (0, DIRTY)}
        report = guard.build_report(self.repos, "https://doltremoteapi.dolthub.com/o/s", fake_ls_remote(table), lambda u: 404)
        self.assertFalse(report["pass"])
        self.assertEqual(report["findings"], ["o/b: dolt-refs-present"])


class ManifestAndExitTest(unittest.TestCase):
    def test_umbrella_first_then_members_without_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ecosystem.json"
            path.write_text(json.dumps({"repos": [{"gh": "o/a"}, {"gh": "o/b"}, {"gh": "o/a"}]}))
            self.assertEqual(guard.platform_repos(path), [guard.UMBRELLA, "o/a", "o/b"])

    def test_real_manifest_yields_seven_repos(self):
        repos = guard.platform_repos(Path(__file__).resolve().parent.parent / "ecosystem.json")
        self.assertEqual(len(repos), 7)
        self.assertEqual(repos[0], guard.UMBRELLA)

    def test_strict_exit_codes(self):
        remote = ["--beads-remote", "https://doltremoteapi.dolthub.com/o/s"]
        original = (guard.git_ls_remote, guard.http_get_status)
        try:
            guard.http_get_status = lambda u: 404
            with contextlib.redirect_stdout(io.StringIO()):
                guard.git_ls_remote = fake_ls_remote({})
                self.assertEqual(guard.main(["--strict", *remote]), 0)
                guard.git_ls_remote = lambda url: (0, DIRTY)
                self.assertEqual(guard.main(["--strict", *remote]), 1)
                self.assertEqual(guard.main(remote), 0)
        finally:
            guard.git_ls_remote, guard.http_get_status = original

if __name__ == "__main__":
    unittest.main()
