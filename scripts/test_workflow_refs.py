"""Validate remote action and reusable workflow refs in the umbrella's CI."""

from pathlib import Path
import re
import unittest

import yaml


def versioned(reference):
    if reference.startswith("./"):
        return True
    if reference.startswith("docker://"):
        return bool(re.search(r"@sha256:[0-9a-f]{64}$", reference))
    return bool(re.fullmatch(r"[^@\s]+@(?:[0-9a-f]{40}|v?\d+(?:\.\d+){0,2})", reference))


class WorkflowReferences(unittest.TestCase):
    def test_workflows(self):
        workflows = Path(__file__).resolve().parents[1] / ".github" / "workflows"
        for path in sorted(workflows.glob("*.y*ml")):
            for job in yaml.safe_load(path.read_text())["jobs"].values():
                for node in [job, *job.get("steps", [])]:
                    if "uses" in node:
                        with self.subTest(path=path.name, uses=node["uses"]):
                            self.assertTrue(versioned(node["uses"]))

    def test_policy(self):
        self.assertFalse(versioned("owner/repo@main"))
        self.assertFalse(versioned("owner/repo/.github/workflows/test.yml@latest"))
        self.assertTrue(versioned("actions/checkout@v7"))
        self.assertTrue(versioned("./.github/actions/fixture"))
