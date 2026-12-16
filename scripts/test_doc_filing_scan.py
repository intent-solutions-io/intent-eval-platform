"""Tests for the /doc-filing v4.6 classifier and its frozen-legacy baseline."""

import contextlib
import io
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import doc_filing_scan as scan


class ClassifyFile(unittest.TestCase):
    def cls(self, rel, governed=()):
        return scan.classify_file(rel, governed)

    def test_compliant_project_doc(self):
        self.assertEqual(self.cls("001-RA-AUDT-baseline-map.md"), ("compliant", []))

    def test_subdoc_suffixes_are_compliant(self):
        self.assertEqual(self.cls("005a-PM-TASK-auth.md")[0], "compliant")
        self.assertEqual(self.cls("006-1-PM-RISK-access.md")[0], "compliant")

    def test_type_not_listed_for_category_needs_correction(self):
        cls, issues = self.cls("007-OD-REPT-release-notes.md")
        self.assertEqual(cls, "needs-correction")
        self.assertIn("type 'REPT' not listed for category OD", issues)

    def test_codes_registered_in_v46_are_compliant(self):
        for name in (
            "010-AT-SPEC-gate-contract.md",
            "011-AT-DECR-predicate-choice.md",
            "012-AT-STND-signing-policy.md",
            "013-AA-AUDT-trust-root.md",
            "014-AA-EVAL-two-emitter-check.md",
            "015-RR-LAND-eval-landscape.md",
            "016-RR-INTL-harness-brief.md",
        ):
            self.assertEqual(self.cls(name), ("compliant", []), name)

    def test_registering_a_category_does_not_admit_every_type_under_it(self):
        cls, issues = self.cls("017-RR-NOTE-loose-notes.md")
        self.assertEqual(cls, "needs-correction")
        self.assertIn("type 'NOTE' not listed for category RR", issues)
        self.assertEqual(self.cls("018-AA-SPEC-not-an-aa-type.md")[0], "needs-correction")

    def test_the_baseline_file_itself_is_not_a_document(self):
        report = scan.scan(["000-docs/000-INDEX.md", "000-docs/.filing-baseline.json"])
        self.assertEqual(report["files"], 1)

    def test_three_letter_type_and_dotted_version_fail_the_shape(self):
        for name in ("007-DR-RFC-wire-format.md", "001-AA-AACR-release-v0.1.0.md"):
            cls, issues = self.cls(name)
            self.assertEqual(cls, "needs-correction", name)
            self.assertIn("filename is not NNN-CC-ABCD-description.ext", issues)

    def test_long_description_alone_is_an_exception(self):
        cls, issues = self.cls("003-PP-PLAN-platform-strategy-trust-layer-and-rigor.md")
        self.assertEqual(cls, "exception")
        self.assertEqual(issues, ["description has 6 words (limit 4)"])

    def test_canonical_docs_allow_five_words_but_no_suffix_or_nesting(self):
        self.assertEqual(self.cls("000-DR-STND-one-two-three-four-five-six.md")[0], "exception")
        self.assertEqual(self.cls("000-DR-STND-one-two-three-four-five.md")[0], "compliant")
        self.assertIn("suffix on a 000-* canonical doc", self.cls("000a-DR-STND-filing.md")[1])
        self.assertIn(
            "000-* canonical doc nested in a folder",
            self.cls("012-OD-vps-migration/000-DR-STND-filing.md")[1],
        )

    def test_folders(self):
        self.assertEqual(self.cls("012-OD-vps-migration/013-OD-DEPL-cutover-plan.md")[0], "compliant")
        self.assertIn("uncoded folder 'audit'", self.cls("audit/README.md")[1])
        self.assertIn("nested more than one level", self.cls("012-OD-vps/sub/013-OD-DEPL-plan.md")[1])
        self.assertIn("non-AA doc in 000-aars/", self.cls("000-aars/009-PP-PLAN-next.md")[1])
        self.assertEqual(self.cls("000-aars/002-AA-AACR-phase-review.md")[0], "compliant")

    def test_governed_elsewhere(self):
        self.assertEqual(self.cls("evidence/x/home.png", ("evidence/",)), ("governed-elsewhere", []))


class Scan(unittest.TestCase):
    def test_reused_number_and_missing_index_are_reported(self):
        report = scan.scan(
            [
                "000-docs/010-AT-ARCH-gate-design.md",
                "000-docs/010-TQ-TEST-harness-baseline.md",
                "000-docs/010a-AT-ARCH-gate-appendix.md",
            ]
        )
        self.assertFalse(report["has_index"])
        self.assertEqual(list(report["reused_numbers"]), ["010"])
        self.assertTrue(scan.failed(report))

    def test_companions_sharing_a_stem_are_not_reuse(self):
        report = scan.scan(
            [
                "000-docs/000-INDEX.md",
                "000-docs/018-RA-AUDT-two-emitter-check.md",
                "000-docs/018-RA-AUDT-two-emitter-check.json",
            ]
        )
        self.assertEqual(report["reused_numbers"], {})
        self.assertFalse(scan.failed(report))

    def test_this_repository_passes_against_its_own_baseline(self):
        baseline = scan.load_baseline(scan.ROOT / "000-docs" / ".filing-baseline.json")
        report = scan.scan(scan.tree(scan.ROOT), "intent-eval-platform", baseline)
        problems = [r for r in report["rows"] if r["class"] == "needs-correction"]
        self.assertEqual(problems, [])
        self.assertEqual(report["stale_baseline"], [])
        self.assertFalse(scan.failed(report))


LEGACY = "000-docs/020-DR-RFC-old-design.md"          # three-letter type, cited elsewhere
LONG = "000-docs/021-PP-PLAN-one-two-three-four-five.md"   # five-word description


class Baseline(unittest.TestCase):
    """A committed baseline freezes legacy names; anything new must comply."""

    def base(self, frozen=(), reused=()):
        return {"frozen": set(frozen), "reused_numbers": set(reused)}

    def scan(self, paths, baseline):
        return scan.scan(["000-docs/000-INDEX.md", *paths], "", baseline)

    def test_a_frozen_legacy_file_does_not_fail(self):
        report = self.scan([LEGACY, LONG], self.base([LEGACY, LONG]))
        self.assertEqual(report["counts"], {"compliant": 1, "legacy-frozen": 2})
        self.assertFalse(scan.failed(report))

    def test_a_new_misnamed_file_fails_even_when_others_are_frozen(self):
        new = "000-docs/022-DR-RFC-brand-new.md"
        report = self.scan([LEGACY, new], self.base([LEGACY]))
        self.assertEqual([r["path"] for r in report["rows"] if r["class"] == "needs-correction"], [new])
        self.assertTrue(scan.failed(report))

    def test_a_new_long_description_fails_under_a_baseline(self):
        without = scan.scan(["000-docs/000-INDEX.md", LONG])
        self.assertFalse(scan.failed(without))  # no baseline: reported, not failed
        report = self.scan([LONG], self.base())
        self.assertEqual(report["counts"].get("needs-correction"), 1)
        self.assertTrue(scan.failed(report))

    def test_an_entry_whose_file_is_gone_or_fixed_is_stale(self):
        gone = self.scan([], self.base([LEGACY]))
        self.assertEqual(gone["stale_baseline"], [LEGACY])
        self.assertTrue(scan.failed(gone))
        fixed = "000-docs/020-AT-DSGN-old-design.md"
        report = self.scan([fixed], self.base([fixed]))
        self.assertEqual(report["stale_baseline"], [fixed])
        self.assertTrue(scan.failed(report))

    def test_frozen_number_reuse_passes_and_new_reuse_fails(self):
        pair = ["000-docs/040-AT-DECR-first-topic.md", "000-docs/040-PP-PLAN-second-topic.md"]
        self.assertFalse(scan.failed(self.scan(pair, self.base(reused=["040"]))))
        other = ["000-docs/041-AT-DECR-first-topic.md", "000-docs/041-PP-PLAN-second-topic.md"]
        report = self.scan(pair + other, self.base(reused=["040"]))
        self.assertEqual(list(report["reused_numbers"]), ["041"])
        self.assertTrue(scan.failed(report))

    def test_a_frozen_reuse_that_no_longer_exists_is_stale(self):
        report = self.scan(["000-docs/040-AT-DECR-first-topic.md"], self.base(reused=["040"]))
        self.assertEqual(report["stale_baseline"], ["reused number 040"])
        self.assertTrue(scan.failed(report))


class BaselineFile(unittest.TestCase):
    """The command-line path: read, refuse, write and shrink a baseline file."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        self.docs = self.root / "000-docs"
        self.docs.mkdir()
        (self.docs / "000-INDEX.md").write_text("# Index\n", encoding="utf-8")
        (self.docs / "020-DR-RFC-old-design.md").write_text("old\n", encoding="utf-8")
        self.git = ["git", "-C", str(self.root)]
        subprocess.run(self.git + ["init", "-q"], check=True)
        subprocess.run(self.git + ["add", "."], check=True)
        self.file = self.docs / ".filing-baseline.json"

    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                return scan.main(["--path", str(self.root), *args]), out.getvalue(), err.getvalue()
            except SystemExit as exit_:
                return exit_.code, out.getvalue(), err.getvalue()

    def add(self, name):
        (self.docs / name).write_text("x\n", encoding="utf-8")
        subprocess.run(self.git + ["add", "."], check=True)

    def test_write_then_check_passes_and_a_new_misnamed_file_fails(self):
        self.assertEqual(self.run_main("--write-baseline", str(self.file))[0], 0)
        self.assertEqual(json.loads(self.file.read_text())["frozen"], [LEGACY])
        subprocess.run(self.git + ["add", "."], check=True)
        self.assertEqual(self.run_main("--baseline", str(self.file), "--check")[0], 0)
        self.add("021-DR-RFC-brand-new.md")
        code, out, _ = self.run_main("--baseline", str(self.file), "--check")
        self.assertEqual(code, 1)
        self.assertIn("needs-correction: 000-docs/021-DR-RFC-brand-new.md", out)

    def test_an_existing_baseline_cannot_grow(self):
        self.run_main("--write-baseline", str(self.file))
        before = self.file.read_text()
        self.add("021-DR-RFC-brand-new.md")
        code, _, err = self.run_main("--write-baseline", str(self.file))
        self.assertEqual(code, 1)
        self.assertIn("refusing to grow the baseline", err)
        self.assertIn("000-docs/021-DR-RFC-brand-new.md", err)
        self.assertEqual(self.file.read_text(), before)

    def test_an_existing_baseline_can_shrink(self):
        self.run_main("--write-baseline", str(self.file))
        subprocess.run(self.git + ["mv", "000-docs/020-DR-RFC-old-design.md", "000-docs/020-AT-DSGN-old-design.md"], check=True)
        code, out, _ = self.run_main("--baseline", str(self.file), "--check")
        self.assertEqual(code, 1)
        self.assertIn("stale baseline entry", out)
        self.assertEqual(self.run_main("--write-baseline", str(self.file))[0], 0)
        self.assertEqual(json.loads(self.file.read_text())["frozen"], [])
        self.assertEqual(self.run_main("--baseline", str(self.file), "--check")[0], 0)

    def test_an_unreadable_or_malformed_baseline_is_exit_2_not_a_pass(self):
        code, _, err = self.run_main("--baseline", str(self.root / "missing.json"), "--check")
        self.assertEqual(code, 2)
        self.assertIn("cannot use baseline", err)
        for bad in (
            "not json",
            json.dumps({"schema": "something/else", "frozen": []}),
            json.dumps({"schema": scan.BASELINE_SCHEMA, "frozen": "000-docs/a.md"}),
            json.dumps({"schema": scan.BASELINE_SCHEMA, "frozen": [LEGACY, LEGACY]}),
            json.dumps({"schema": scan.BASELINE_SCHEMA, "frozen": ["README.md"]}),
            json.dumps({"schema": scan.BASELINE_SCHEMA}),
        ):
            self.file.write_text(bad, encoding="utf-8")
            code, _, err = self.run_main("--baseline", str(self.file), "--check")
            self.assertEqual(code, 2, bad)
            self.assertIn("cannot use baseline", err)

    def test_baseline_flags_need_path_and_exclude_each_other(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as raised:
                scan.main(["--members", "--baseline", str(self.file)])
        self.assertEqual(raised.exception.code, 2)
        code, _, err = self.run_main("--baseline", str(self.file), "--write-baseline", str(self.file))
        self.assertEqual(code, 2)
        self.assertIn("cannot be combined", err)


class RepoOption(unittest.TestCase):
    """--path --repo applies the scanned member's own GOVERNED_ELSEWHERE rules."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        docs = self.root / "000-docs"
        (docs / "evidence" / "run").mkdir(parents=True)
        (docs / "000-INDEX.md").write_text("# Index\n", encoding="utf-8")
        (docs / "evidence" / "run" / "home.png").write_bytes(b"png")
        git = ["git", "-C", str(self.root)]
        subprocess.run(git + ["init", "-q"], check=True)
        subprocess.run(git + ["add", "."], check=True)

    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                return scan.main(list(args)), out.getvalue(), err.getvalue()
            except SystemExit as exit_:
                return exit_.code, out.getvalue(), err.getvalue()

    def test_member_rules_apply_only_when_the_repo_is_named(self):
        code, out, _ = self.run_main("--path", str(self.root), "--check")
        self.assertEqual(code, 1)
        self.assertTrue(out.startswith("intent-eval-platform "))
        code, out, _ = self.run_main("--path", str(self.root), "--repo", "intent-eval-dashboard", "--check")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("intent-eval-dashboard "))
        self.assertIn("governed-elsewhere=1", out)

    def test_unknown_repo_and_repo_without_path_are_usage_errors(self):
        code, _, err = self.run_main("--path", str(self.root), "--repo", "not-a-member")
        self.assertEqual(code, 2)
        self.assertIn("--repo must be one of", err)
        code, _, err = self.run_main("--members", "--repo", "intent-eval-dashboard")
        self.assertEqual(code, 2)
        self.assertIn("only with --path", err)


if __name__ == "__main__":
    unittest.main()
