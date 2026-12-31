# Faculty demonstration and viva guide

**Aim:** show how to challenge a simulated finding by following a public claim back to a fact, an authority and a judicial response. Allow 15 minutes. Keep the [illustrated walkthrough](user_guide.md) open as a fallback.

## Before reviewers arrive

- Start one backend and the frontend. Check health, the indexed corpus, `ollama list` or provider quota, and both browser origins.
- Open the workspace in a fresh tab to keep **Explore sample** available. Use a separate tab for the live run. Keep previously completed authorized records open. Never display an environment file, API key, operator credential or private request headers.
- If available, select an existing evaluation run and check its split, review status and sample size. An empty list on a clean installation is expected. Use the [captured smoke run](assets/screenshots/16-evaluation.png) if needed.
- Check the monitor in advance. A case owner can see their own trial. Use the operator view only when authorized and unlock it privately. Keep the [recorded timeline](assets/screenshots/18-timeline.png) available.
- Rehearse the sample verdict and one Guided move. Do not run Chroma audits in parallel with local inference. A single inference slot may block a second live trial.

## Live teaching record

The following historical exercise comes from the [existing Lalita fixture](../backend/evaluate_debate.py). It is a simplified teaching record.

| Field | Entry |
| --- | --- |
| Title | L. v. Government of UP (2013) |
| Facts | A parent reported an alleged kidnapping in writing. Police initially took no action. An FIR was registered after the parent approached the superintendent. Assume the written report disclosed a cognizable offence. Its truth had not been tested. |
| Question | If the information already discloses a cognizable offence, can police first test its truth through a preliminary inquiry before registering the FIR? |
| Jurisdiction and law label | India · CrPC Section 154 |

Ask the audience to distinguish the assumption about disclosure from the truth of the allegation. Invite them to locate the passage used by each advocate. A previously indexed judgment can influence this exercise. It is a known development example.

## Fifteen-minute run of show

| Time | Action | Point to explain |
| --- | --- | --- |
| 00–02 | Open the sample watch dispute. Ask whether later conduct resolves initial consent. | A plausible conclusion needs a traceable inference. Identify the disputed fact before opening the finding. |
| 02–04 | Show the [architecture](architecture.md) and [isolation figure](assets/diagrams/04-isolation.svg). | Public court history connects the speakers. Private retrieval and strategy stay separate. |
| 04–05 | Submit the historical teaching record in the second tab. | Select AI simulation. Explain provider choice, access and the three-round sequence. |
| 05–07 | While inference runs, inspect a completed argument in the sample. Open Evidence and Argument map. | Compare claim, passage and inference. Identify a qualification the speaker must address. |
| 07–09 | Show the [three Moot editors](moot_court.md). Use the prepared Guided session if the slot is free. | Research, hints and review differ. The learner writes the submission. |
| 09–11 | Return to the live run if ready. Otherwise use the sample verdict and label it. | Open the judge's note, decisive point and round impacts. Explain why score totals need not determine the result. |
| 11–13 | Open Evaluation and identify the split and denominator. | Distinguish retrieval relevance, reviewed correctness and stability. One recorded trial cannot establish general accuracy. |
| 13–14 | Open Monitor and select the timeline. | Explain a slow turn, reporting coverage and retries. A trial can complete after a draft rejection. |
| 14–15 | Return to the original question. Invite one criticism of the reasoning. | Name a missing authority, uncertain premise or limitation and propose an independent check. |

**If the model fails**, acknowledge the failure, show the safe status and continue with a previously completed record. Do not repeatedly restart a paid trial. The sample interface and this guide remain usable without cloud access once installed.

## Viva questions and defensible answers

| Question | Answer to demonstrate |
| --- | --- |
| Why separate agents? | Different roles must challenge each other. Show the role projections and explain that a shared base model can still share biases. |
| Why LangGraph? | Show the conditional transition after the judge and the separate final node. A fresh graph also scopes each advocate's memory. |
| Why retrieval and hybrid ranking? | A provision number benefits from lexical matching. A paraphrase benefits from vector similarity. Show an actual passage and its source identity. |
| How do you prevent fabricated citations? | IDs must resolve within the allowed evidence. Server-side reconstruction checks text and metadata. Semantic checks can still misclassify an inference. |
| Can one advocate see the other’s strategy? | The adapters project permitted fields into isolated calls. Cite the concurrent isolation tests and distinguish this from a process sandbox. |
| How does the judge decide? | Show independent round assessments and the ordered findings. Explain that insufficient support can lead to abstention. |
| What is the difference between quality and accuracy? | A correct yes/no answer can omit the decisive issue. The separate rubric checks reasoning and engagement. |
| Why 20 cases? | This is a purposive, manageable historical sample covering five categories. It does not estimate population performance. |
| How is leakage handled? | Neutral inputs, separate references, audited dates and target exposure diagnostics. Two holdout probes encountered statutory quotations from target PDFs. |
| Why support multiple providers? | The same adapters permit local and remote execution under common rules. Only paired live results could establish comparable behaviour. |
| How would you scale it? | Move process-local admissions and ownership to shared services, profile retrieval and queue pressure, and validate concurrent workers before expanding traffic. |
| What did you personally contribute? | Show commits, design decisions and tests you can explain. Identify reused frameworks, model services and assisted work accurately. Do not claim authorship beyond your evidence. |

Close with the [limitations](limitations.md). This is an educational project, not a substitute for professional legal advice.
