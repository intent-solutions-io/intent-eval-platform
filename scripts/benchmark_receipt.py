"""Verify the Phase A.0 historical receipt and its public correction links."""

import base64
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urljoin

from evals_registry import Links, fetch

SCORECARD = "https://labs.intentsolutions.io/eval-sets/j-rig-bench/"
WALKTHROUGH = SCORECARD + "phase-a0/"
LAB = "https://github.com/jeremylongshore/intent-eval-lab"
REVISION = "8485827364e67cbc9f91a023a576cf2ad570836c"
DIRECTORY = "/evidence/phase-a-0-baseline/"
ARTIFACT = "evidence-bundle.json"
BUNDLE = "evidence-bundle.sigstore.json"
RAW = LAB.replace("github.com", "raw.githubusercontent.com") + "/" + REVISION + DIRECTORY
INDEX = 1689291334
REKOR = f"https://rekor.sigstore.dev/api/v1/log/entries?logIndex={INDEX}"
IDENTITY = LAB + "/.github/workflows/sign-evidence-bundle.yml@refs/heads/main"
ISSUER = "https://token.actions.githubusercontent.com"
CORRECTION = LAB + "/blob/main/000-docs/124-AT-DECR-phase-a0-evidence-correction-2026-10-19.md"


def verify_signature(payload, bundle):
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        (work / ARTIFACT).write_bytes(payload)
        (work / BUNDLE).write_bytes(bundle)
        subprocess.run([
            "cosign", "verify-blob", "--new-bundle-format", "--bundle", BUNDLE,
            "--certificate-identity", IDENTITY, "--certificate-oidc-issuer", ISSUER,
            ARTIFACT,
        ], cwd=work, check=True, timeout=90)


def check(fetch_url=fetch, verify=verify_signature):
    def download(url):
        destination, body = fetch_url(url)
        if destination != url:
            raise ValueError(f"unexpected redirect: {url} to {destination}")
        return body

    for page, references in [(SCORECARD, [WALKTHROUGH, REKOR]),
                             (WALKTHROUGH, [CORRECTION, REKOR])]:
        links = {urljoin(page, href) for href in Links(download(page)).anchors}
        for href in references:
            if href not in links:
                raise ValueError(f"{page} lacks link to {href}")

    payload = download(RAW + ARTIFACT)
    bundle = download(RAW + BUNDLE)
    verify(payload, bundle)
    entries = json.loads(bundle)["verificationMaterial"]["tlogEntries"]
    if len(entries) != 1 or entries[0]["logIndex"] != str(INDEX):
        raise ValueError(f"signed bundle does not identify the historical Rekor index {INDEX}")
    entry = entries[0]
    public = json.loads(download(REKOR))
    if not isinstance(public, dict) or len(public) != 1:
        raise ValueError("expected one public Rekor entry")
    record = next(iter(public.values()))
    if (record["logIndex"] != INDEX or record["body"] != entry["canonicalizedBody"]
            or record["logID"] != base64.b64decode(entry["logId"]["keyId"], validate=True).hex()
            or str(record["integratedTime"]) != entry["integratedTime"]):
        raise ValueError("public Rekor entry differs from the verified bundle")
    return f"Verified historical Phase A.0 artifact sha256:{hashlib.sha256(payload).hexdigest()} at Rekor index {INDEX} and both Labs pages' receipt/correction links."


if __name__ == "__main__":
    try:
        print(check())
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f"Public benchmark verification failed: {error}")
