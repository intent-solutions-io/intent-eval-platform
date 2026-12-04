"""Offline controls for README links, artifact verification and Rekor binding."""

import json
import re
import subprocess
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import benchmark_receipt as proof


class HistoricalReceiptTest(unittest.TestCase):
    def setUp(self):
        def page(*urls):
            return "".join(f'<a href="{url}">reference</a>' for url in urls).encode()
        self.entry = {"logIndex": str(proof.INDEX), "canonicalizedBody": "YWI=",
                      "integratedTime": "42", "logId": {"keyId": "AQI="}}
        self.public = {"body": "YWI=", "integratedTime": 42, "logID": "0102",
                       "logIndex": proof.INDEX}
        self.resources = {
            proof.SCORECARD: page(proof.REKOR, "phase-a0/"),
            proof.WALKTHROUGH: page(proof.REKOR, proof.CORRECTION),
            proof.RAW + proof.ARTIFACT: b"historical fixture",
        }
        self.verify = Mock()

    def fetch(self, url):
        if url == proof.REKOR:
            return url, json.dumps({"uuid": self.public}).encode()
        if url == proof.RAW + proof.BUNDLE:
            return url, json.dumps({"verificationMaterial": {"tlogEntries": [self.entry]}}).encode()
        return url, self.resources[url]

    def test_success(self):
        self.assertIn(str(proof.INDEX), proof.check(self.fetch, self.verify))
        self.verify.assert_called_once_with(b"historical fixture", self.fetch(proof.RAW + proof.BUNDLE)[1])

    def test_readme_links_match_checked_proof(self):
        readme = (Path(__file__).resolve().parents[1] / "README.md").read_text()
        section = readme.split("## See it live", 1)[1].split("\n---", 1)[0]
        links = set(re.findall(r'\]\((https://[^)]+)\)', section))
        repository = proof.LAB + "/blob/" + proof.REVISION + proof.DIRECTORY
        for expected in (proof.REKOR, proof.SCORECARD, proof.WALKTHROUGH,
                         repository + proof.ARTIFACT, repository + proof.BUNDLE):
            self.assertIn(expected, links)

    def test_signature_failure_propagates(self):
        self.verify.side_effect = subprocess.CalledProcessError(1, "cosign")
        with self.assertRaises(subprocess.CalledProcessError):
            proof.check(self.fetch, self.verify)

    def test_verifier_passes_exact_bytes_and_identity(self):
        def inspect(args, *, cwd, check, timeout):
            self.assertEqual((cwd / proof.ARTIFACT).read_bytes(), b"blob\n")
            self.assertEqual((cwd / proof.BUNDLE).read_bytes(), b"signature\n")
            self.assertEqual(args, ["cosign", "verify-blob", "--new-bundle-format",
                "--bundle", proof.BUNDLE, "--certificate-identity", proof.IDENTITY,
                "--certificate-oidc-issuer", proof.ISSUER, proof.ARTIFACT])
            self.assertTrue(check)
        with patch("benchmark_receipt.subprocess.run", side_effect=inspect):
            proof.verify_signature(b"blob\n", b"signature\n")

    def test_wrong_log_record(self):
        for key in self.public:
            with self.subTest(key=key), patch.dict(self.public, {key: "wrong"}):
                with self.assertRaisesRegex(ValueError, "differs"):
                    proof.check(self.fetch, self.verify)

    def test_wrong_index_in_bundle(self):
        self.entry["logIndex"] = "1"
        with self.assertRaisesRegex(ValueError, "historical Rekor index"):
            proof.check(self.fetch, self.verify)

    def test_generic_page_cannot_replace_correction(self):
        self.resources[proof.WALKTHROUGH] = b"<h1>Page unavailable</h1>"
        with self.assertRaisesRegex(ValueError, "lacks link"):
            proof.check(self.fetch, self.verify)

    def test_redirect_fails_even_for_identical_artifact(self):
        def redirected(url):
            _, data = self.fetch(url)
            return (url + "/other" if url == proof.RAW + proof.ARTIFACT else url), data
        with self.assertRaisesRegex(ValueError, "unexpected redirect"):
            proof.check(redirected, self.verify)
