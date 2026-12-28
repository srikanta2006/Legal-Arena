# Conditional advocacy with local Ollama

One previously seen railway case and one new fictional case, three rounds per trial, using `llama3:latest`. The [frozen comparison](CONDITIONAL_BLIND.json) preserves the baseline and the first frozen revision. Only the second case was blind. The [first corrective run](CONDITIONAL_REGRESSION.json) and [final reruns](CONDITIONAL_FINAL.json) are development checks on known inputs. All data here is educational simulation output, with errors and no independent legal grading.

## Protocol

The railway baseline is the same input and saved trial as the last element-verification run. One new topic was randomly selected between theft and discovery. The developer knew the choices and questions. Ollama generated the facts without seeing the earlier transcripts. The new case and baseline result remained hidden until the app code was frozen. The SHA-256 of the frozen Python file hash list was `4B2E1BFC03AB7F930FC470994C8656BB0BAD6904CAD5A1C91778BEDEBE7D7F10`. The holdout input digest was `0ED6EC922A8E87FF4CE9848A29020D674CA94A6034D64CD96688BE38FF47129F`.

A model proposes a reading of a public fact. The server binds the premise to an eligible record number and independently retrieved rule. A second call to the same model checks grounding, relevance, scope and invented events. For selected issues the engine supplies the direction of the consequence, so opposing wording alone cannot demonstrate genuine disagreement. Conditionals are marked on the public submission. They can be scored for advocacy, but their text is excluded from the decision prompt and the fallback verdict candidates. The element checks use the case record independently.

## Findings

The first railway development trial allowed the prosecution to jump to ultimate justification. Restricting the effect to a specific condition stopped that formulation. In the frozen run the defence still echoed the opposing inference. Both the baseline and revision left the continuing danger and necessity questions unresolved.

The blind case involved a silver chain described in police custody and later found among belongings. Both baseline and frozen verdicts overextended the discovery exception. The judge treated detention as evidence of confession and unsuccessful searches as evidence of discovery. These are failed verdicts. Later changes restricted the scope using the retrieved partial-discovery rule, rejected the two unsupported evidence links and blocked unconditional fallback on contested branches.

The first corrective run produced conditional openings from both sides on both cases but no applications in direct challenge replies. The next revision used a shorter reply schema with one interpretation, an opposing inference and a reason. Local choice numbers are converted back to the original fact IDs.

## Results

Each line covers six submissions and four explicit challenges. Scores are prosecution / defence out of 90. All cases reached a final record, with six sourced submissions and five matched response links per trial. The opening defence submission responds to the prosecution even though no explicit challenge has been issued yet.

| Case | Version | Applications | Conditional applications | Applied challenge replies | Score |
|---|---|---:|---:|---:|---:|
| Railway | Baseline | 0 | 0 | 0 | 60/63 |
| Railway | Frozen | 3 | 1 | 1 | 64/73 |
| Railway | First correction | 2 | 2 | 0 | 63/66 |
| Railway | Final | 1 | 1 | 0 | 64/60 |
| Silver chain | Baseline | 2 | 0 | 1 | 66/68 |
| Silver chain | Frozen | 2 | 1 | 1 | 71/60 |
| Silver chain | First correction | 2 | 2 | 0 | 65/59 |
| Silver chain | Final | 3 | 3 | 1 | 70/59 |

In the final railway trial, the prosecution interpreted the intervention as a chance to exercise restraint. No opposing application cleared review. The judge kept both elements open. In the final silver-chain trial the judge restricted the potential use of the statement to discovery-related information and recorded the evidentiary gaps. That limitation is enforced by the engine using the retrieved rule. The defence's opening did not clearly connect detention length to the scope of discovery. The prosecution's third-round reply distinguished the suspect's statement from the officers' mental note, but was similar to its opening (cosine 0.8618). A flagged pair is a review signal, not proof of identical meaning.

The application total rose from 2/12 at baseline to 4/12 on the final known cases. Only 1/8 explicit challenges had an applied answer at baseline and on the final reruns. The blind comparison alone shows no increase on the unseen case. These counts track published text, not correctness. The same model both drafts and audits. There was no independent grading or live Groq comparison.

## Replay

Each JSON file contains two comparisons under railway and holdout. Save either cases object as a manifest and run `python benchmark_blind.py manifest.json --output trials` from the backend against the configured server. Use `python compare_blind.py manifest.json before after comparison.json` for paired saved runs. Use separate directories for each run. Case registration writes new fictional records.
