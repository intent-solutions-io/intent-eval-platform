"""Tests for scripts/lesson_proposal.py: excluded or sensitive content never reaches a proposal."""

import contextlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lesson_proposal as lp

ROOT = lp.ROOT
PARTNERS = re.compile("Acmecorp|Globex Labs", re.IGNORECASE)
SHA = "0123456789abcdef0123456789abcdef01234567"


def spec(**overrides):
    base = {
        "title": "Grep strict consumers before adding a wire-contract field",
        "repo": "intent-eval-dashboard",
        "commit": SHA,
        "source_refs": ["jeremylongshore/intent-eval-dashboard#139", "src/eval-reports/unified-report.ts"],
        "file_paths": ["src/eval-reports/unified-report.ts"],
        "subjects": ["unified-report", "zod-strict"],
        "problem": "A strict parser rejected every current report.",
        "verified_cause": "An optional upstream field was missing from a strict schema.",
        "fix": "Accept the optional fields; keep the schema strict.",
        "tests": "Parser tests plus a real report parsed with both schemas.",
        "applicable_policy": "Contracts compose at the schema layer.",
        "scope": "Consumers of j-rig/unified-report/v1.",
        "limitations": "Only the internal generator was affected.",
        "supersedes": None,
        "lesson": "Before adding a field to a cross-repo report, search consumers for strict schemas.",
    }
    base.update(overrides)
    return base


def sample_for(entry: str) -> str:
    """A concrete path that the exclusion entry is meant to catch."""
    concrete = entry.replace("**/", "x/").replace("*", "x")
    if not entry.endswith("/"):
        return concrete
    anchored = "/" in entry.rstrip("/")
    return f"{concrete}f.txt" if anchored else f"a/{concrete}f.txt"


class ExclusionCoverage(unittest.TestCase):
    def setUp(self):
        self.config = json.loads((ROOT / "lesson-exclusions.json").read_text(encoding="utf-8"))

    def test_every_configured_exclusion_refuses_a_matching_path(self):
        for repo, extra in self.config["repos"].items():
            for entry in self.config["common"] + extra:
                path = sample_for(entry)
                with self.subTest(repo=repo, entry=entry, path=path):
                    findings = lp.check(spec(repo=repo, file_paths=[path]), PARTNERS, ROOT)
                    self.assertTrue(any("is excluded by" in f for f in findings), findings)
                    self.assertEqual(lp.excluded_by(path, lp.load_exclusions(ROOT, repo)) is not None, True)

    def test_exclusion_config_names_exactly_the_platform_repos(self):
        self.assertEqual(set(self.config["repos"]), set(lp.known_repos(ROOT)))

    def test_repo_specific_exclusions_stay_with_their_repo(self):
        lab_private = spec(repo="intent-eval-lab", file_paths=[".private/notes.md"])
        self.assertTrue(lp.check(lab_private, PARTNERS, ROOT))
        self.assertEqual(lp.check(spec(repo="intent-eval-lab", file_paths=["evidence/2026/REPORT.md"]),
                                  PARTNERS, ROOT), [])
        self.assertEqual(lp.check(spec(repo="intent-eval-core", file_paths=["src/projects/index.ts"]),
                                  PARTNERS, ROOT), [])

    def test_anchored_directory_patterns_match_at_any_depth_below_their_root(self):
        patterns = lp.load_exclusions(ROOT, "intent-eval-lab")
        for path in ("sandboxes/data/a.txt", "sandboxes/x/y/data/a.txt", "evidence/run.json"):
            with self.subTest(path=path):
                self.assertIsNotNone(lp.excluded_by(path, patterns))
        self.assertIsNone(lp.excluded_by("docs/sandboxes/x/data.md", patterns))

    def test_dot_segments_cannot_hide_an_excluded_path(self):
        for path in ("./evidence/private.json", "docs/../evidence/private.json", "evidence/./x/run.json"):
            with self.subTest(path=path):
                findings = lp.check(spec(repo="intent-eval-lab", file_paths=[path]), PARTNERS, ROOT)
                self.assertTrue(any("is excluded by" in f for f in findings), findings)
        self.assertTrue(lp.check(spec(repo="j-rig-skill-binary-eval", file_paths=["./skill/eval.smoke.yaml"]),
                                 PARTNERS, ROOT))

    def test_citing_an_excluded_directory_itself_is_refused(self):
        for repo, path in (("intent-eval-core", "api/temp"), ("intent-eval-core", "api/temp/"),
                           ("intent-eval-lab", "sandboxes/x/data"), ("intent-eval-dashboard", "src/secrets")):
            with self.subTest(repo=repo, path=path):
                findings = lp.check(spec(repo=repo, file_paths=[path]), PARTNERS, ROOT)
                self.assertTrue(any("is excluded by" in f for f in findings), findings)

    def test_github_blob_and_raw_urls_are_screened_like_paths(self):
        for url in ("https://github.com/o/r/blob/main/.ingest-store/state.json",
                    "https://github.com/o/r/raw/0123abc/site-internal/x.html",
                    "https://raw.githubusercontent.com/o/r/main/.ingest-store/state.json",
                    "https://github.com/o/r/blob/main/%2Eenv"):
            with self.subTest(url=url):
                findings = lp.check(spec(source_refs=[url]), PARTNERS, ROOT)
                self.assertTrue(any("is excluded by" in f for f in findings), findings)
        self.assertEqual(lp.ref_paths("https://github.com/o/r/pull/139"), [])

    def test_drive_and_backslash_refs_are_refused_before_suffix_parsing(self):
        for ref in ("C:/work/notes.txt", "C:\\work\\notes.txt", "src\\a.ts:12"):
            with self.subTest(ref=ref):
                findings = lp.check(spec(source_refs=[ref]), PARTNERS, ROOT)
                self.assertTrue(any("repo-relative" in f or "POSIX path" in f for f in findings), findings)
        self.assertEqual(lp.ref_paths("src/a.ts:12-20#L3"), [("src/a.ts", False)])

    def test_paths_inside_source_refs_are_checked_too(self):
        findings = lp.check(spec(file_paths=[], source_refs=["config/.env.local#L3"]), PARTNERS, ROOT)
        self.assertIn("path 'config/.env.local' is excluded by '.env*'", findings)

    def test_urls_and_issue_refs_are_not_treated_as_paths(self):
        refs = ["https://github.com/jeremylongshore/intent-eval-dashboard/pull/139", "owner/repo#12", "#7"]
        self.assertEqual(lp.check(spec(source_refs=refs), PARTNERS, ROOT), [])

    def test_absolute_escaping_and_windows_paths_are_refused(self):
        for path in ("/etc/passwd", "~/notes.md", "../intent-eval-lab/x.md", "src\\a.ts", "C:/x.ts"):
            with self.subTest(path=path):
                self.assertTrue(lp.check(spec(file_paths=[path]), PARTNERS, ROOT))


class TextScreening(unittest.TestCase):
    def assertRefused(self, fragment, **overrides):
        findings = lp.check(spec(**overrides), PARTNERS, ROOT)
        self.assertTrue(any(fragment in f for f in findings), findings)

    def test_partner_names_are_refused_in_any_field_case_insensitively(self):
        self.assertRefused("lesson: contains a partner name", lesson="seen at ACMECORP last week")
        self.assertRefused("subjects: contains a partner name", subjects=["globex labs"])

    def test_credential_shaped_strings_are_refused(self):
        token = "ghp_" + "A1" * 18
        self.assertRefused("GitHub token", fix=f"export TOKEN={token}")
        self.assertRefused("age secret key", tests="AGE-SECRET-KEY-1" + "Q" * 30)
        self.assertRefused("private key block", lesson="-----BEGIN OPENSSH " + "PRIVATE KEY-----")
        self.assertRefused("API key", problem="sk-ant-" + "x" * 24)

    def test_home_paths_and_ip_addresses_are_refused(self):
        self.assertRefused("local home path", verified_cause="see /" + "home/someone/notes")
        self.assertRefused("IPv4 address", scope="host 10.1.2.3")

    def test_required_fields_commit_and_repo_are_validated(self):
        self.assertRefused("problem: required", problem="")
        self.assertRefused("commit: must be a full", commit="abc123")
        self.assertRefused("is not the umbrella or a platform member", repo="some-other-repo")


class SpecShape(unittest.TestCase):
    def test_non_text_fields_are_refused_before_screening(self):
        cases = {"title": {"safe": "ghp_" + "A1" * 18}, "lesson": ["a", "b"], "subjects": [1],
                 "source_refs": {"a": 1}, "limitations": 3}
        for field, value in cases.items():
            with self.subTest(field=field):
                findings = lp.check(spec(**{field: value}), PARTNERS, ROOT)
                self.assertTrue(any(f.startswith(f"{field}: must be") for f in findings), findings)

    def test_whitespace_only_required_text_is_refused(self):
        for field in ("lesson", "title", "scope"):
            with self.subTest(field=field):
                self.assertIn(f"{field}: required", lp.check(spec(**{field: "   \n"}), PARTNERS, ROOT))

    def test_commit_with_trailing_newline_is_refused(self):
        findings = lp.check(spec(commit=SHA + "\n"), PARTNERS, ROOT)
        self.assertIn("commit: must be a full 40-character lowercase SHA", findings)

    def test_newlines_cannot_forge_header_lines(self):
        content = lp.render(spec(problem="real problem\nCommit: " + "f" * 40))["content"]
        header = content.split("\n\n", 1)[0].splitlines()
        self.assertEqual(len(header), len(lp.HEADER_FIELDS))
        self.assertEqual([line for line in header if line.startswith("Commit:")], [f"Commit: {SHA}"])


class Subjects(unittest.TestCase):
    """brain_capture treats subjects as supersession keys, not tags."""

    def test_repo_is_never_added_as_a_subject(self):
        self.assertEqual(lp.render(spec(subjects=None))["subjects"], [])
        self.assertNotIn("intent-eval-dashboard", lp.render(spec())["subjects"])

    def test_subjects_must_be_capture_schema_slugs(self):
        for bad in ("Zod Strict", "zod strict", "a..b", "-lead", "trail.", "a" * 97, "a_b"):
            with self.subTest(subject=bad):
                findings = lp.check(spec(subjects=[bad]), PARTNERS, ROOT)
                self.assertTrue(any("is not a lowercase dot or hyphen slug" in f for f in findings), findings)
        self.assertEqual(lp.check(spec(subjects=["hosting.vps", "iep.lessons.strict-consumers"]),
                                  PARTNERS, ROOT), [])

    def test_at_most_eight_subjects(self):
        findings = lp.check(spec(subjects=[f"s{i}" for i in range(9)]), PARTNERS, ROOT)
        self.assertIn("subjects: at most 8 supersession keys", findings)
        self.assertEqual(lp.check(spec(subjects=[f"s{i}" for i in range(8)]), PARTNERS, ROOT), [])


class Rendering(unittest.TestCase):
    def test_header_carries_every_contract_field_in_order(self):
        out = lp.render(spec())
        labels = [line.split(":", 1)[0] for line in out["content"].splitlines()[:11]]
        self.assertEqual(labels, [label for _, label in lp.HEADER_FIELDS])
        self.assertIn("Supersedes: none", out["content"])
        self.assertTrue(out["content"].rstrip().endswith("search consumers for strict schemas."))
        self.assertEqual(out["subjects"], ["unified-report", "zod-strict"])
        self.assertEqual(out["filePaths"], ["src/eval-reports/unified-report.ts"])


class TrackedVerification(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        for name in ("ecosystem.json", "lesson-exclusions.json"):
            shutil.copy(ROOT / name, self.root / name)
        (self.root / "docs").mkdir()
        (self.root / "docs" / "tracked.md").write_text("x\n", encoding="utf-8")
        (self.root / ".gitignore").write_text("local-notes.md\n", encoding="utf-8")
        (self.root / "local-notes.md").write_text("private\n", encoding="utf-8")
        git = ["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        subprocess.run(git[:3] + ["init", "-q"], check=True)
        subprocess.run(git + ["add", "."], check=True)
        subprocess.run(git + ["commit", "-q", "--no-verify", "-m", "fixture"], check=True)
        self.commit = subprocess.run(git[:3] + ["rev-parse", "HEAD"], check=True,
                                     capture_output=True, text=True).stdout.strip()

    def proposal(self, path):
        return spec(repo=lp.UMBRELLA, commit=self.commit, file_paths=[path], source_refs=["#1"])

    def test_tracked_path_passes_and_ignored_local_file_is_refused(self):
        self.assertEqual(lp.check(self.proposal("docs/tracked.md"), PARTNERS, self.root,
                                  verify_tracked=True), [])
        findings = lp.check(self.proposal("local-notes.md"), PARTNERS, self.root, verify_tracked=True)
        self.assertEqual(findings, [f"path 'local-notes.md' is not tracked in {lp.UMBRELLA} at {self.commit[:12]}"])


    def test_inherited_git_dir_cannot_redirect_the_tracked_check(self):
        other = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, other)
        git = ["git", "-C", str(other), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        subprocess.run(git[:3] + ["init", "-q"], check=True)
        (other / "only-in-other.md").write_text("x\n", encoding="utf-8")
        subprocess.run(git + ["add", "."], check=True)
        subprocess.run(git + ["commit", "-q", "--no-verify", "-m", "other"], check=True)
        other_commit = subprocess.run(git[:3] + ["rev-parse", "HEAD"], check=True,
                                      capture_output=True, text=True).stdout.strip()
        with unittest.mock.patch.dict("os.environ", {"GIT_DIR": str(other / ".git")}):
            self.assertFalse(lp.tracked(self.root, other_commit, "only-in-other.md"))


class CommandLine(unittest.TestCase):
    def run_cli(self, payload, *extra):
        with tempfile.TemporaryDirectory() as tmp:
            spec_path = Path(tmp) / "spec.json"
            spec_path.write_text(json.dumps(payload), encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = lp.main([str(spec_path), *extra])
            return code, out.getvalue(), err.getvalue()

    def with_pattern(self, payload):
        with tempfile.TemporaryDirectory() as tmp:
            pattern = Path(tmp) / "pattern.txt"
            pattern.write_text(PARTNERS.pattern, encoding="utf-8")
            return self.run_cli(payload, "--partner-pattern-file", str(pattern))

    def test_accepted_proposal_prints_capture_arguments(self):
        code, out, _ = self.with_pattern(spec())
        self.assertEqual(code, 0)
        self.assertEqual(set(json.loads(out)), {"title", "content", "filePaths", "subjects"})

    def test_refused_proposal_prints_nothing_to_stdout(self):
        code, out, err = self.with_pattern(spec(file_paths=["secrets.prod.yaml"]))
        self.assertEqual((code, out), (1, ""))
        self.assertIn("REFUSE path 'secrets.prod.yaml'", err)

    def test_missing_partner_pattern_fails_closed(self):
        with tempfile.TemporaryDirectory() as empty:
            code, out, err = self.run_cli(spec(), "--members-root", empty)
        self.assertEqual((code, out), (2, ""))
        self.assertIn("fail closed", err)

    def test_unreadable_or_invalid_partner_pattern_fails_closed(self):
        code, out, err = self.run_cli(spec(), "--partner-pattern-file", "/nonexistent/pattern.txt")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("configuration error", err)
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "pattern.txt"
            bad.write_text("(unclosed", encoding="utf-8")
            code, out, _ = self.run_cli(spec(), "--partner-pattern-file", str(bad))
        self.assertEqual((code, out), (2, ""))

    def test_default_pattern_is_read_from_the_lab_guard(self):
        with tempfile.TemporaryDirectory() as members:
            guard = Path(members) / "intent-eval-lab" / lp.LAB_GUARD
            guard.parent.mkdir(parents=True)
            guard.write_text("        run: |\n          PATTERN='Acmecorp|Globex Labs'\n", encoding="utf-8")
            code, _, err = self.run_cli(spec(lesson="Acmecorp"), "--members-root", members)
        self.assertEqual(code, 1)
        self.assertIn("contains a partner name", err)


class ScreenText(unittest.TestCase):
    """--screen-text reuses the lesson text screens for text that is not a lesson (a search query)."""

    def run_screen(self, text, *extra, pattern=PARTNERS.pattern):
        with tempfile.TemporaryDirectory() as tmp:
            args = ["--screen-text", *extra]
            if pattern is not None:
                path = Path(tmp) / "pattern.txt"
                path.write_text(pattern, encoding="utf-8")
                args += ["--partner-pattern-file", str(path)]
            out, err = io.StringIO(), io.StringIO()
            with unittest.mock.patch("sys.stdin", io.StringIO(text)), \
                    contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = lp.main(args)
            return code, out.getvalue(), err.getvalue()

    def test_clean_text_passes_and_prints_nothing(self):
        self.assertEqual(self.run_screen("strict schema consumers", "--label", "query"), (0, "", ""))

    def test_every_lesson_text_screen_applies(self):
        cases = {
            "contains a partner name": "what did ACMECORP ask for",
            "contains a GitHub token": "ghp_" + "A1" * 18,
            "contains a bearer credential": "Authorization: Bearer " + "a1B2" * 8,
            "contains a local home path": "notes under /" + "home/someone/plans",
            "contains an IPv4 address": "host 10.1.2.3 is slow",
            "contains a control character": "strict\x1b[2Jschemas",
        }
        for fragment, text in cases.items():
            with self.subTest(fragment=fragment):
                code, out, err = self.run_screen(text, "--label", "query")
                self.assertEqual((code, out), (1, ""))
                self.assertIn(f"REFUSE query: {fragment}", err)

    def test_findings_never_echo_the_screened_text(self):
        secret = "ghp_" + "Z9" * 18
        _, out, err = self.run_screen(f"token {secret} for Acmecorp")
        self.assertNotIn(secret, out + err)
        self.assertNotIn("Acmecorp", out + err)

    def test_empty_and_oversized_text_are_refused(self):
        self.assertEqual(self.run_screen("  \n")[0], 1)
        code, _, err = self.run_screen("a" * (lp.MAX_SCREEN_TEXT + 1))
        self.assertEqual(code, 1)
        self.assertIn("longer than", err)

    def test_screen_uses_the_same_function_as_the_lesson_gate(self):
        text = "seen at Globex Labs from 10.0.0.1"
        self.assertEqual(lp.screen_text("lesson", text, PARTNERS), lp.text_findings("lesson", text, PARTNERS))

    def test_missing_or_broken_partner_pattern_fails_closed(self):
        with tempfile.TemporaryDirectory() as empty:
            code, out, err = self.run_screen("anything", "--members-root", empty, pattern=None)
        self.assertEqual((code, out), (2, ""))
        self.assertIn("fail closed", err)
        self.assertEqual(self.run_screen("anything", pattern="(unclosed")[0], 2)

    def test_screen_mode_rejects_a_spec_and_a_bad_label(self):
        self.assertEqual(self.run_screen("x", "spec.json")[0], 2)
        self.assertEqual(self.run_screen("x", "--label", "Bad Label!")[0], 2)

    def test_a_spec_is_still_required_without_screen_mode(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as raised:
            lp.main([])
        self.assertEqual(raised.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
