import fs from "node:fs";
import { evaluate } from "promptfoo";

const evidence = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
// The local provider replays verified observations. Its output is data, never code/template text.
const provider = { id: () => "offline-evidence", callApi: async () => ({ output: JSON.stringify(evidence) }) };
const assertions = [
  ["Authenticated", "JSON.parse(output).authenticated === true"],
  ["Required passing gates", `const d = JSON.parse(output);
return d.policy.required_gates.every(id => d.rows.some(r => r.id === id) && d.rows.filter(r => r.id === id).every(r => r.decision === "pass"));`],
  ["Forbidden verdicts", `(() => { const d = JSON.parse(output); return d.rows.every(r => !d.policy.forbid_decisions.includes(r.decision)); })()`],
  ["Measurement provenance", 'JSON.parse(output).rows.every(r => r.provider !== "stub" && r.groundTruth !== false)'],
].map(([metric, value]) => ({type:"javascript", metric, value}));
const evaluated = await evaluate({prompts:["Evaluate release evidence."], providers:[provider],
  tests:[{assert:assertions}], writeLatestResults:false}, {cache:false,maxConcurrency:1});
const summary = await evaluated.toEvaluateSummary();
const [row] = summary.results;
if (summary.results.length !== 1 || summary.stats.errors !== 0 ||
    row.gradingResult?.componentResults?.length !== assertions.length ||
    row.gradingResult.componentResults.some(r => typeof r.pass !== "boolean" || r.reason?.startsWith("Custom function threw error:"))) {
  throw Error("Incomplete or errored assertion evaluation: " + JSON.stringify(summary.stats));
}
fs.writeSync(3,row.success ? "allow\n":"block\n");
