import json
import os
import sys

from deepeval import evaluate
from deepeval.evaluate.configs import AsyncConfig, CacheConfig, DisplayConfig
from deepeval.metrics import BaseMetric
from deepeval.test_case import LLMTestCase

class ReleaseRequirement(BaseMetric):
    threshold = 1
    def __init__(self,name,assertion):
        self.name,self.assertion = name,assertion
    def measure(self,test_case,*args,**kwargs):
        self.score = float(self.assertion(json.loads(test_case.actual_output)))
        self.success = self.score == self.threshold
        self.reason = self.name
        return self.score
    async def a_measure(self,test_case,*args,**kwargs):
        return self.measure(test_case)
    def is_successful(self):
        return self.success
    @property
    def __name__(self):
        return self.name

def run():
    evidence = json.load(open(sys.argv[1]))
    def required(data):
        for gate in data["policy"]["required_gates"]:
            matches = [r for r in data["rows"] if r["id"]==gate]
            if not matches or any(r["decision"]!="pass" for r in matches):
                return False
        return True
    requirements = {
        "Authenticated":lambda d:d["authenticated"],
        "Required passing gates":required,
        "Forbidden verdicts":lambda d:all(r["decision"] not in d["policy"]["forbid_decisions"] for r in d["rows"]),
        "Measurement provenance":lambda d:all(r["provider"]!="stub" and r["groundTruth"] is not False for r in d["rows"]),
    }
    metrics = [ReleaseRequirement(name,fn) for name,fn in requirements.items()]
    case = LLMTestCase(input="Determine release eligibility",actual_output=json.dumps(evidence))
    result = evaluate(test_cases=[case],metrics=metrics,async_config=AsyncConfig(run_async=False),
        cache_config=CacheConfig(write_cache=False,use_cache=False),
        display_config=DisplayConfig(show_indicator=False,print_results=False,inspect_after_run=False))
    [row] = result.test_results
    if not row.metrics_data or len(row.metrics_data)!=len(metrics) or any(m.error or m.success is None for m in row.metrics_data):
        raise RuntimeError("incomplete deterministic metrics")
    os.write(3,b"allow\n" if row.success else b"block\n")
if __name__=="__main__":
    run()
