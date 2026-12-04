import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from verify import ROOT, read_rows, verify


class ReleasePacketTest(unittest.TestCase):
    def test_external_round(self):
        reference = read_rows(ROOT / "records.jsonl")
        first_round = [r for r in reference if r["round"] == 1]
        with tempfile.TemporaryDirectory() as d, patch("builtins.print"):
            path = Path(d) / "outside.jsonl"

            def check(rows):
                path.write_text("".join(json.dumps(r) + "\n" for r in rows))
                verify(path)

            check(first_round)
            with self.assertRaisesRegex(ValueError, "missing replay"):
                check(first_round[1:])
            with self.assertRaisesRegex(ValueError, "repeated observation"):
                check(first_round + first_round[:1])
            original = first_round[0]
            opposite = "allow" if original["verdict"] == "block" else "block"
            with self.assertRaisesRegex(ValueError, "replay differs"):
                check([dict(original, verdict=opposite), *first_round[1:]])
            with self.assertRaisesRegex(ValueError, "successful exit"):
                check([dict(original, verdict="allow", exit=2), *first_round[1:]])
            with self.assertRaisesRegex(ValueError, "invalid timing"):
                check([dict(original, wall_seconds=float("inf")), *first_round[1:]])


if __name__ == "__main__":
    unittest.main()
