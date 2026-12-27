# Shared courtroom benchmark

Educational simulations only. The [public records](SHARED_COURTROOM_BENCHMARK.json) contain model errors and should not be used for legal advice. The comparison uses the [same eight scenarios](OLLAMA_EIGHT_CASES.md) and local Ollama with `llama3:latest`. Each trial went through API registration, streaming and three requested rounds. The implementation and corpus both changed, so this comparison cannot isolate the effect of the model or any single change.

| Metric | Baseline | Full shared-engine run |
|---|---:|---:|
| Trials reaching a final record | 3/8 | 8/8 |
| Scored rounds | 12/24 | 24/24 |
| Published submissions with source metadata | 28 | 48 |
| Cross-side matches of normalized first paragraphs | 3 | 0 |

Seven of the eight final records contained a substantive answer. One abstained and one of the seven reversed the burden of proof. Only 11 of 48 submissions had an explicit application pass the review step. Even that check missed incorrect statements. The rest generally paired a source-backed point or qualification with a fact reference. Two bail applications repeated the cooperation point in different words. The exact-match metric misses paraphrases and the engine varies wording on revisited issues.

## Full run before targeted fixes

Scores are prosecution / defence out of 90. They measure advocacy under the simulation rubric. The judge does not select the verdict by score. Applications count explicit published explanations out of six submissions per trial.

| Case | Scores | Applications | Review |
|---|---:|---:|---|
| FIR | 75/69 | 1 | Directly addressed the stipulated disclosure and the timing of registration. |
| Arrest | 74/71 | 0 | Distinguished missing recorded reasons from an inference about the officer's thinking. |
| Circumstantial | 73/74 | 3 | **Failed**. The finding questioned innocence. Two applications used this framing. |
| Private defence | 71/77 | 3 | The finding distinguished the later blow. One argument ignored the end of the threat. |
| Confession | 74/73 | 1 | Distinguished the whole statement from information tied to discovery. |
| Theft | 70/67 | 1 | **Abstained**. An argument improperly used the later conversion to characterize the original taking. |
| Bail | 74/73 | 2 | Left authorship unresolved and set out conditions in the reasoning. |
| Assembly | 71/76 | 0 | Considered the citywide duration, lack of specific assessment and shorter route. It inferred a purpose for the shorter route. |

## Subsequent live regression trials

The reruns are separate observations on cases used for development. They do not establish accuracy on unseen cases. The JSON keeps the original outputs, including errors.

* Circumstantial evidence scored 73/74. The reviewed first-round submission supplied the answer that the visit alone did not complete the chain. One application passed.
* Theft scored 70/71. The judge separated initial consent and intent from possible later conversion. No application passed.
* Private defence scored 70/75. The contradictory submission disappeared, but the judge abstained. No application passed.
* The final private-defence recheck scored 70/75. The finding identified the agreed withdrawal and absence of continuing danger. The test also checks a renewed threat.

## Scope and limitations

Groq tool calling, Groq native schema and Ollama schema paths were replayed offline through the graph with identical mocked responses. Only Ollama ran live. The shared checks enforce the same constraints, but model behavior, provider errors and output quality can differ.

The engine binds curated summaries to specific retrieved documents and text anchors. It uses topic patterns and a limited fallback for explicitly identified statutory text. It cannot establish that every exception or relevant authority is present. For some recurring fact patterns the engine composes a constrained finding from specific rule and fact combinations. These include missing arrest records, unverified message authorship, timing of consent and withdrawal. Wording, chronology, multiple parties or different property can defeat pattern matching. The same model checks its own proposed inferences in a separate call, which can repeat its errors.

The full run preceded the final changes to fact references, schema retries, scoring and evidentiary checks. Only the named cases were rerun afterward. A blind evaluation with independently reviewed cases and a live Groq comparison remain outstanding. See the [setup instructions](../README.md#shared-courtroom-engine).
