# Agent design

[Architecture](architecture.md) / Agents · [Courtroom walkthrough](user_guide.md)

A trial tests opposing interpretations of an agreed record. The role names are simulation conventions. In a benchmark, the proposition and assignment define which side argues yes. A role name alone cannot determine the correct outcome.

## Debate privacy boundaries

![Separate memories and verified public submissions](assets/diagrams/04-isolation.svg)

[DebateGraph](../backend/app/graph/debate_graph.py) compiles a fresh graph on each invocation. [Node adapters](../backend/app/graph/nodes.py) copy permitted state into Pydantic projections. Only the five public debate input fields can seed the graph. An advocate gets its own memory closure. The opposing closure is never passed as input.

| Recipient | Permitted working material |
| --- | --- |
| Prosecution | Case, supplied laws, round, latest defence position if available, court questions, selected public history summaries, own retrieval and memory |
| Defence | Equivalent public data plus the current prosecution position, own retrieval and memory |
| Round judge | Facts, question, public submissions and IRAC records, cited sources, round number, limit and prior public rounds |
| Final judge | Judicial projection including the full chronological record and latest observations |
| Browser | Published submissions, cited passages with provenance, public issues, questions, scores and final explanations |
| Monitor | Allowlisted identifiers, counts, timings, statuses and classified errors |

Private calls enter a fresh execution context with tracing disabled. Only the deadline and permitted telemetry context cross into it. Identical sources on both sides can result from independent searches of the same catalog. Model providers still process the inputs sent to them. This is application-level isolation for trusted code. Echo checks can miss paraphrases and reject ordinary repetition.

## How an argument is built

Consider the sample watch dispute. One party says the handover was voluntary. The other points to what happened later. Ask which fact supports an inference **at the moment of taking**. A later event may be relevant without answering that timing question.

| Step | Behaviour to inspect | Implementation |
| --- | --- | --- |
| Frame the issue | Select a disputed point and carry forward open questions. Compare earlier applications before repeating a point. | [Progression](../backend/app/agents/progression.py) |
| Select support | Retrieve independently. Build eligible rule candidates from verified evidence. Keep the numbered fact and rule references separate. | [Shared courtroom](../backend/app/agents/courtroom.py) |
| Build IRAC | State the issue, rule, application and conclusion. Link the public submission to a premise and the prior turn when applicable. | [Public issue types](../backend/app/models/issues.py) |
| Test elements | Check each required condition. Distinguish a supported fact, an opposing reading and an unresolved element. Test proposed premise links against the selected fact. | [Element checks](../backend/app/agents/elements.py) |
| Contest the inference | Challenge, qualify or concede. Explain what changes if a disputed reading is rejected. A valid response link alone cannot prove a substantive rebuttal. | [Conditional reasoning](../backend/app/agents/conditional.py) |
| Verify and publish | Check authority membership, source text, claims and permitted fields. Reject attempts to publish private notes. | [RAG safeguards](rag_design.md#citation-verification) |

The server maintains turn identity and binds public sources. Structured submission data can be absent when the evidence cannot support it. Factual-only statements must stay within the record. An unsupported proposition does not establish its opposite.

## Progression and correction

Round one opens the dispute. Defence can answer the current prosecution immediately. The next prosecution turn sees the previous defence submission. Subsequent turns can use public gaps, prior applications and contested facts to avoid repeating the same inference. The engine does not guarantee novelty or force the same topic sequence in every case.

The private adapter permits up to three attempts for eligible validation failures. A later advocate attempt may be constrained to a factual response. Provider throttling and timeouts follow [separate transport rules](security.md). The browser receives committed events only. An internal rejection can therefore coexist with a completed trial.

## Judicial history

![Judicial assessment and decision](assets/diagrams/07-judge.svg)

[The judge](../backend/app/agents/judge.py) assesses each side on legal validity, logical coherence and precedent support. Each dimension is an integer from 0 to 10, giving 30 possible points per side per round. Observations explain the assessment. Questions and required clarifications guide subsequent replies.

Each completed evaluation appends a PublicRound with both submissions, cited evidence, scores, observations, questions and public issue records where available. The court can examine the public history without receiving either side's uncited search results. The final assessment requires ordered round impacts, a decisive round, an explanation of what turned the case and verified authority references. Compare these with the transcript. A score total describes advocacy quality. The legal outcome requires separate reasoning.

The court can report insufficient relevant authority, unresolved facts or insufficient support for a definitive finding. A missing verdict due to an exception is a different outcome. A valid record demonstrates structure and source traceability, not guaranteed substantive accuracy.

## Inspect the boundary

Run from `backend` in the configured environment:

```sh
python -m pytest -q tests/test_isolation.py tests/test_history.py tests/test_boundary_integrity.py tests/test_shared_engine.py
```

See [Moot Court](moot_court.md) for the checkpointed human path. A move rebuilds its public context rather than persisting a private conversation. [Research history](research.md) explains how the design evolved.
