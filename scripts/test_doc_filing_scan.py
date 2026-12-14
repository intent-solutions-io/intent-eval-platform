"""Tests for the /doc-filing v4.5 classifier."""

import contextlib
import io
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

    def test_house_codes_are_a_documented_exception(self):
        self.assertEqual(self.cls("010-AT-SPEC-gate-contract.md"), ("exception", ["house code AT-SPEC"]))
        self.assertEqual(self.cls("011-RR-LAND-landscape.md")[0], "exception")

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

    def test_this_repository_has_no_filing_findings(self):
        report = scan.scan(scan.tree(scan.ROOT), "intent-eval-platform")
        problems = [r for r in report["rows"] if r["class"] == "needs-correction"]
        self.assertEqual(problems, [])
        self.assertTrue(report["has_index"])
        self.assertEqual(report["reused_numbers"], {})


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
