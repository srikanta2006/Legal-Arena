# Eight-scenario LegalArena benchmark

This is a research evaluation of simulated advocacy. The outputs are unreviewed model text, including unsupported statements. They should not be used as legal guidance.

The application ran at commit `1f76d3e` on local Ollama with `llama3:latest` (365c0bd3c000), one registration per case, three rounds requested, standard internal retries, unchanged retrieval and validation. The first fixture repeats the existing Lalita simulation. The other seven are fictional. [Public trial records and source metadata](OLLAMA_EIGHT_CASES.json) include all committed submissions and partial results. They exclude private strategy and withheld drafts.

## Results

Scores are prosecution / defence out of 30 per round. A dash means the judge never completed that round. Totals only cover completed trials.

| Scenario | R1 | R2 | R3 | Total /90 | Outcome | Review |
|---|---|---|---|---|---|---|
| FIR | 27/24 | 26/22 | 26/22 | 79/68 | Prosecution, R1 | Matches earlier baseline. The rule and stipulated premise are both addressed. |
| Arrest | 26/23 | — | — | — | Stopped at P2 | Relevant Arnesh Kumar opening. Logs include inline-reference rejections. |
| Circumstantial | 26/25 | 25/26 | 23/27 | 74/78 | Defence, R2 | Generic burden rule. An unsupported inference about other evidence passed review. Two cross-speaker repeats. |
| Private defence | 26/23 | — | — | — | Stopped at D2 | Unrelated public-servant discussion despite a shopkeeper scenario. |
| Confession | 26/25 | — | — | — | Stopped at D2 | Both discovery and police-confession provisions appeared, but the second prosecution submission combined propositions while citing one passage. |
| Theft | 25/26 | 25/21 | 23/27 | 73/74 | Defence, R3 | The excerpt did not support the misappropriation classification. Severance and cheating distracted from consent and intent. One cross-speaker repeat. |
| Anticipatory bail | — | — | — | — | Stopped at D1 | The opening cited a bail passage. No adversarial evaluation or verdict. |
| Constitutional rights | — | — | — | — | Stopped at D1 | An arrest judgment passed review for a peaceful assembly question. No indexed constitutional authority. |

Three verdicts, five citation-validation stops, 12 scored rounds, 28 published submissions with source IDs. Completion is not correctness. Citation errors can represent several validation failures, so they do not prove attempted fabrication. The offline cross-speaker check compares first paragraphs after removing formatting and an optional agreement prefix. Reuse can also reflect a legitimate concession. The application's embedding score compares the speaker against their own earlier points. Neither test establishes legal merit.

## Provider implications

The two providers share retrieval, the trusted source catalogue, graph isolation, public history, and final record checks. Ollama alone gets the local speaking and challenge protocol, novelty and issue tracking, coherence caps and disputed-fact verdict guard. Groq follows the generic advocate and judge prompts with a separate claim-review schema. No Groq calls were made. The configured model name and structured-output support need verification before testing that path. This run cannot estimate Groq accuracy.

A paired comparison should pin the corpus, case payloads, provider model names and generation settings. Use several runs and human grading of rule accuracy, fact application, source entailment, novelty and justified abstention. Compare underlying public outputs rather than relying only on each model's self-assigned scores.

## Reproduction

Start the API on loopback port 8011 with the intended provider configured. From the backend directory, run the following with the existing backend Python environment. Each run needs a fresh output folder. Only the synthetic fixtures in the runner are used.

```powershell
python benchmark_scenarios.py --output .pytest_cache/eight_new
python benchmark_scenarios.py --output .pytest_cache/eight_new --summarize
```

The harness does not change the running server's provider. No trial is sent to Groq unless the API itself is configured to use Groq.
