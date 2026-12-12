"""Tests for the signing supply-chain pin check."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import signing_pins

SHA = "881c63bd87e38389154debd8331404ce7ca8a3ab"


def workflow(*steps):
    body = "\n".join(steps)
    return f"on: push\njobs:\n  sign:\n    runs-on: ubuntu-latest\n    steps:\n{body}\n"


class Policy(unittest.TestCase):
    def check(self, *steps):
        return signing_pins.check_workflow(workflow(*steps), "w.yml")

    def test_pinned_installer_with_exact_release_passes(self):
        self.assertEqual(
            self.check(
                f"      - uses: sigstore/cosign-installer@{SHA} # v4.1.4",
                "        with:",
                "          cosign-release: v2.5.2",
            ),
            [],
        )

    def test_movable_tag_is_refused(self):
        findings = self.check(
            "      - uses: sigstore/cosign-installer@v3",
            "        with:",
            "          cosign-release: v2.5.2",
        )
        self.assertEqual(len(findings), 1)
        self.assertIn("not a commit SHA", findings[0])

    def test_installer_without_release_is_refused(self):
        findings = self.check(f"      - uses: sigstore/cosign-installer@{SHA}")
        self.assertEqual(len(findings), 1)
        self.assertIn("no exact cosign-release", findings[0])

    def test_inexact_release_is_refused(self):
        for release in ("v2", "latest", "v2.5", "2.5.2"):
            with self.subTest(release=release):
                findings = self.check(
                    f"      - uses: sigstore/cosign-installer@{SHA}",
                    "        with:",
                    f"          cosign-release: {release}",
                )
                self.assertEqual(len(findings), 1)

    def test_other_signing_actions_need_a_sha(self):
        for action in (
            "sigstore/gh-action-sigstore-python@v3.5.0",
            "actions/attest-build-provenance@v4",
            "slsa-framework/slsa-github-generator/.github/workflows/x.yml@v2.1.0",
        ):
            with self.subTest(action=action):
                self.assertEqual(len(self.check(f"      - uses: {action}")), 1)

    def test_mixed_case_action_names_are_still_checked(self):
        findings = self.check("      - uses: Sigstore/Cosign-Installer@v3")
        self.assertEqual(len(findings), 2)
        findings = self.check(f"      - uses: sigstore/COSIGN-INSTALLER@{SHA}")
        self.assertEqual(len(findings), 1)
        self.assertIn("no exact cosign-release", findings[0])

    def test_reusable_workflow_job_is_checked(self):
        text = (
            "on: push\njobs:\n  provenance:\n"
            "    uses: slsa-framework/slsa-github-generator/.github/workflows/g.yml@v2.1.0\n"
        )
        self.assertEqual(len(signing_pins.check_workflow(text, "w.yml")), 1)

    def test_non_signing_and_local_actions_are_ignored(self):
        self.assertEqual(
            self.check(
                "      - uses: actions/checkout@v7",
                "      - uses: ./.github/actions/local",
                "      - run: cosign version",
            ),
            [],
        )


class Scan(unittest.TestCase):
    def test_path_scan_exit_codes(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / ".github" / "workflows"
            folder.mkdir(parents=True)
            target = folder / "sign.yml"
            target.write_text(workflow("      - uses: sigstore/cosign-installer@v3"))
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(signing_pins.main(["--path", root]), 1)
            target.write_text(
                workflow(
                    f"      - uses: sigstore/cosign-installer@{SHA}",
                    "        with:",
                    "          cosign-release: v2.5.2",
                )
            )
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(signing_pins.main(["--path", root]), 0)

    def test_unparseable_workflow_is_an_error_not_a_pass(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / ".github" / "workflows"
            folder.mkdir(parents=True)
            (folder / "bad.yml").write_text("jobs: [unclosed\n")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(signing_pins.main(["--path", root]), 2)

    def test_missing_checkout_is_an_error_not_a_pass(self):
        with tempfile.TemporaryDirectory() as root:
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(signing_pins.main(["--path", str(Path(root) / "nope")]), 2)

    def test_existing_checkout_without_workflows_passes(self):
        with tempfile.TemporaryDirectory() as root:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(signing_pins.main(["--path", root]), 0)

    def test_umbrella_workflows_are_clean(self):
        root = Path(__file__).resolve().parents[1]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(signing_pins.main(["--path", str(root)]), 0)


if __name__ == "__main__":
    unittest.main()
