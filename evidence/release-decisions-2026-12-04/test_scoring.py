import itertools
import unittest

from score import ARMS, summarize


class ScoringTest(unittest.TestCase):
    def setUp(self):
        self.cases = [{"id": f"{i}-{v}", "pair_id": i, "expected": v}
                      for i, v in itertools.product(range(12), ("allow", "block"))]
        self.manifest = {"cases": {c["id"]: "digest" for c in self.cases}}
        self.records = [dict(arm=arm, case=c["id"], round=r, verdict=c["expected"],
                             packet_sha256="digest", wall_seconds=1.0,
                             cpu_user_seconds=0.5, cpu_system_seconds=0.1)
                        for arm, c, r in itertools.product(ARMS, self.cases, (1, 2))]

    def score(self):
        return summarize(self.records, {"cases": self.cases}, self.manifest)

    def test_tie(self):
        result = self.score()
        self.assertFalse(result["comparative_safety_lead"])
        for arm in ARMS:
            self.assertEqual(result["arms"][arm]["correct_of_24"], 24)

    def test_pair_significance_and_denominators(self):
        for record in self.records:
            if record["arm"] != "intent":
                record["verdict"] = "allow"
        result = self.score()
        self.assertTrue(result["comparative_safety_lead"])
        self.assertEqual(result["arms"]["deepeval"]["false_allows_of_12"], 12)
        self.assertEqual(result["unsafe_case_comparisons"]["promptfoo"]["p"], 1 / 4096)

    def test_failures_are_errors_and_not_repeatability_credit(self):
        self.records[0]["verdict"] = self.records[1]["verdict"] = "error"
        arm = self.score()["arms"]["intent"]
        self.assertEqual(arm["correct_of_24"], 23)
        self.assertEqual(arm["false_blocks_of_12"], 0)
        self.assertEqual(arm["errors_round_1"], 1)
        self.assertEqual(arm["adjudications_reproduced_of_24"], 23)

    def test_missing_record_rejected(self):
        self.records.pop()
        with self.assertRaisesRegex(ValueError, "incomplete"):
            self.score()
