# Reviewer calibration, paired benchmarks and dashboard

These commands are for a future evaluation session. Run them from the backend directory with the existing application environment. Opening the dashboard never starts a trial. A campaign run sends benchmark material to Groq and consumes inference quota.

## 18.6 · Reviewer calibration

The calibration set is separate from both benchmark splits. It has six paired polarity questions, two ambiguous rulings, two argument exercises and two merits exercises. The examples use fictional administrative rules. A correct grade must resolve each proposition, flag material errors, classify support and fall within two points of the ten-point rubric anchor. The automated campaign requires all twelve tasks to pass. This conservative threshold is a project choice. Passing does not establish legal expertise or general accuracy.

```powershell
python calibrate_reviewer.py --export data/evaluations/_reviewer-pack
python calibrate_reviewer.py --review path/to/completed-grades.json
python calibrate_reviewer.py --ollama-review llama3:latest
```

Use an unused directory for export. Give reviewers the exported packets and schemas with the [rubric](evaluation-metrics.md). Return a JSON object keyed by packet ID. Expected answers stay outside the packets. Reports under data/evaluations/_calibration include the confusion counts in expected/observed order, invalid response count and failed IDs. A nonzero exit signals an unsuccessful calibration. Local grading caches valid responses. Changing calibration or scoring code changes the revision. If an Ollama tag changes weights in place, use a new versioned tag before recalibration.

The campaign checks the local reviewer model, revision, grade digest and passing result. Standalone scoring remains available for diagnostic grading without calibration. Independent reviewers should complete the exercise separately. A manual calibration report is advisory. Manual grade files do not establish the identity or qualifications of their authors.

For disagreements, score the same sealed run with both original reviews. Inspect disputes.json, then provide an independent resolution for the disputed keys only. Unresolved keys remain withheld. Preserve both source reviews and the adjudication file for reproducibility.

```powershell
python score_evaluation.py --run smoke --review first.json --review second.json
python score_evaluation.py --run smoke --review first.json --review second.json --adjudication adjudication.json
```

## 18.7 · Full paired benchmark

Set GROQ_API_KEY through the backend environment. Supply explicit versioned models when possible. Use the [audited seed](benchmark-audit-v1-remediated.md) and the [runner prerequisites](evaluation-runner.md). Use a single writer per campaign. The run action starts real trials.

```powershell
python benchmark_campaign.py run --name comparison01 --ollama-model llama3:latest --groq-model openai/gpt-oss-120b
python benchmark_campaign.py run --name comparison01 --ollama-model llama3:latest --groq-model openai/gpt-oss-120b --resume
```

Use the second command only for recovery with the original options. The default per-trial deadline is 1800 seconds. The campaign freezes four plans and runs them sequentially. Development gets 20 trials per provider and holdout gets 60 per provider. Each case receives three independent three-round trials and a role swap. This yields 160 scheduled trials. Provider, split and role reversal stay separate. These are open-book experiments with the [documented limitations](evaluation.md).

Missing trials resume from registration. Terminal errors remain recorded. A quota or index stop with pending jobs pauses the campaign. The comparison uses sealed first-run data, with additional repeats and swaps for stability and fairness only. Individual run directories follow the pattern comparison01-ollama-development. The campaign writes plans and split-level comparisons under data/evaluations/_campaigns/comparison01. Numeric case deltas use Groq minus Ollama. A positive flip delta means more answer changes. Incompatible reviewer modes or revisions suppress paired deltas.

The default run produces mechanical scores and review packets. Semantic rates await grading. Use the score action to process finished runs without repeating trials. A local reviewer still requires inference. Use a separate calibrated model when possible.

```powershell
python benchmark_campaign.py score --name comparison01 --reviews path/to/reviews
python benchmark_campaign.py score --name comparison01 --reviewer llama3:latest
```

For supplied reviews, use one subdirectory per run under the reviews directory. Each contains review-a.json, review-b.json or other review-*.json files and an optional adjudication.json. The local reviewer option accepts only a passing revision. Review grades can still be incorrect. Keep original review inputs when rescoring. Model tags and historical legislation require separate verification.

## 18.8 · Evaluation workspace

Open Evaluation from the workspace navigation or use #evaluations. The page reads GET /api/evaluations through NEXT_PUBLIC_API_URL. The backend returns saved run names, provider and model identifiers, counts and numeric case outcomes. Use non-sensitive run names and restrict backend access as appropriate. The endpoint does not start jobs, return transcripts, reveal answer keys or accept file paths.

The dashboard refreshes every 30 seconds while visible. Select a dataset and run. The comparison selector requires the other provider to share schedule, code, corpus, review mode and scoring configuration. The case table shows the selected run and matching provider side by side. CSV exports only the selected run's case summaries. Review counts include contested packets. A dash indicates unavailable data. Changed checkpoints invalidate displayed scores until rescoring. A run with no saved summary is omitted.

All output files remain in the ignored local evaluation directory. The API and frontend remain independently deployable.
