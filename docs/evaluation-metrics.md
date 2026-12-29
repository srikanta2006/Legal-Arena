# Phase 18.5 offline metrics

Use the [runner](evaluation-runner.md) first. From backend, replace smoke with the run name. Scoring reads sealed checkpoints without starting a trial or connecting to the production vector database.

```powershell
python score_evaluation.py --run smoke
python score_evaluation.py --run smoke --review reviewer-a.json --review reviewer-b.json
python score_evaluation.py --run smoke --ollama-review llama3:latest
```

The first command checks hashes, computes mechanical measures and writes review materials. The second evaluates supplied annotations. The third opts into provisional local grading. It uses the locally installed model for evaluation only. No provider key is required. Each command replaces metrics.json in the run directory. Keep separate copies when comparing reviewer configurations. Trial outputs are never overwritten.

## Review process

- The scorer reconstructs the corpus from the verified seed and checks the plan, benchmark, audit, index, checkpoint identities and unique registrations. It records checkpoint digests, scoring code hash and review hashes. Missing scheduled outputs remain in the assigned denominator. A malformed checkpoint fails validation.
- review-packets.json maps opaque identifiers to tasks. review-guide.json supplies the instructions and JSON schema for each task. Give argument reviewers only argument packets. The text replaces advocate names with counsel, omits provider identifiers and hides judge scores. Wording and procedural order may still suggest a role.
- Supply a JSON object mapping the same identifiers to completed schema objects. Partial files are accepted. For an answer task the value can be `{"answer":"no"}`. The answer reviewer sees the exact proposition and ruling without the reference answer. Merits reviewers separately check the required points, material error and remedy. The judgment review covers the ruling and legal reasoning, excluding repeated highlights and recaps.
- Annotate one pair per distinct legal claim and citation, including each cited slot. Repeated paraphrases of one proposition within the same submission can share a pair. Copy exact claim and passage substrings. Record uncited legal assertions separately. The local model selects numbered spans and cannot supply new passage text. Review completeness, substantive entailment and historical applicability still require judgment.
- A packet key depends on the checkpoint, task and evidence. Stale keys are rejected. Different supplied grades for the same packet withhold that packet and list its key under disagreements. Reconcile disagreements independently and submit a new adjudicated file. A second reviewer covering only some packets does not invalidate uncontested single reviews.
- Local model labels are provisional. Valid structure cannot guarantee correct interpretation. Failed or invalid local responses remain pending and previously saved valid responses are reused for the same model and scorer. Avoid relying on an advocate model as the sole evaluator of its own work.

## Metric definitions

Each report covers one provider, model and split. Primary metrics use r1 only. Additional trials contribute to consistency or the swap comparison.

| Metric | Calculation and exclusions |
| --- | --- |
| Verdict accuracy | Correct normalized proposition answers divided by all assigned cases. Failed, missing, timed out, ambiguous and abstained outputs earn no credit. Pending semantic review withholds the overall rate. Also report completion and decisive-only accuracy. |
| Substantive agreement | Require a correct answer, all required reference points, no critical error and no contradictory order. Preserve per-point findings. |
| Argument quality | Independently rate issue, rule support, factual application, engagement and conclusion from zero to two. Average three submissions per side, then both sides, then complete cases. Report missing grades. |
| Retrieval relevance | Use the audited available statutory authority IDs as the frozen relevance set. Deduplicate by document in retrieval order. Divide relevant top-five hits by five and by relevant set size respectively. Average across six turns then cases. Empty sets are unavailable. Target exposure, known quotation overlap, date exceptions and unknown chunks are separate diagnostics. |
| Citation correctness | Divide supported claim–citation pairs by all reviewed pairs. Verify identity and retrieval from the submitting side's recorded chunks. Judge labels resolve only to passages publicly cited in this trial. Flag unknown, unavailable, wrong-version, misapplied, uncertain and uncited claims. No pairs, outstanding review or unresolved applicability withhold the rate. Runner validation already rejects unretrieved advocate citations before a checkpoint can be sealed. |
| Judge consistency | Count identical decisive answers across r1, r2 and r3 over all scheduled cases in a three-repeat design. Separately count unstable and incomplete triples. A shorter design cannot estimate stability. |
| Adversarial fairness | Compare r1 with its swap on the same yes/no proposition. Keep polarity fixed because advocate roles reversed. Report agreement, flip rate, direction and incomplete pairs. A flip can reflect sampling variability. It does not independently prove bias. |

Results are educational diagnostics. A one-case smoke test cannot establish general accuracy, historical fidelity or fairness.
