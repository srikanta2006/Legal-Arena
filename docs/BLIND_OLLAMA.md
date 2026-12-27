# Ollama held-out comparison

Four previously unrun fictional records, three rounds each, using local Ollama with `llama3:latest`. These are educational model outputs that include errors. No independent legal grading took place.

The author wrote two variants per topic. A random draw picked one per pair before the changes. The author saw the candidate pool but opened the selection and baseline outputs only after freezing the first revision. Topics were already covered by the corpus. The draw was hidden from development, with no hidden expected verdicts supplied to the agents. This is a small paired test within familiar topics, with one run per version per case.

[Public records and metrics](BLIND_OLLAMA.json) include both sets of submissions, source metadata, scores, verdicts and the selected inputs. The application count detects an explicit published inference. It does not establish validity. A reply must contain an answer heading. Similarity uses every pair of applications within a trial, including opposing positions, at cosine 0.84 or above. Opening matches compare normalized first paragraphs across speakers.

| Measure | 3705970 | 4a77a62 |
|---|---:|---:|
| Completed trials | 4/4 | 4/4 |
| Rounds | 12 | 12 |
| Submissions with sources | 24/24 | 24/24 |
| Applications | 4/24 | 8/24 |
| Replies with applications | 2/16 | 4/16 |
| High similarity pairs | 0/1 | 0/7 |
| Cross-speaker opening matches | 0 | 1 |

## Review of the frozen runs

* **Violin**. The baseline contradicted itself on consent. The revision applied the express refusal but mentioned a subsequent conversion absent from the record.
* **Seal**. Both versions relied on the missing magistrate and missed the narrow discovery issue in their findings. The revised closing submissions repeated the same fallback line.
* **Knife**. The revised finding distinguished the approaching blade from the later end of danger. The baseline concentrated on when the resident stopped.
* **Badge**. The revised verdict addressed the lost badge and lack of footage. Manual review caught an extended paraphrase across rounds two and three and a speculative cover-up allegation. Neither the automated similarity score nor the model audit caught these failures.

## Follow-up after review

[Targeted regression records](OLLAMA_REGRESSION.json) compare the frozen revision with the subsequent fixes on the seal and badge only. These records were now known. No rerun was substituted into the original comparison.

The engine now tests shorter-clause overlap alongside embeddings, restricts certain speculative formulations, narrows the second attempt to a single fact and rule, rotates exhausted issues, and attaches the retrieved discovery qualification to the general confession rules when the question expressly raises it. The seal verdict distinguished the whole confession from information about the location. The badge verdict addressed the earlier loss report. The repeated opening and speculative allegation did not recur. Applications fell from 5/12 to 3/12 while replies with applications stayed at 3/8. Two published explanations were sentence fragments. The new checks can also reject legitimate conditional arguments. A reduction in semantic repetition across unfamiliar cases remains unproven.

## Replay

From the backend directory, run `python benchmark_blind.py manifest.json` once for a new draw. To replay this exact selection instead, save the top-level `cases` object in BLIND_OLLAMA.json as manifest.json. Start each revision separately with the same local provider and index. Run `python benchmark_blind.py manifest.json --output before --port 8011` and repeat for the other server with a fresh output directory named after. Run `python compare_blind.py manifest.json before after results.json`. The manifest hash covers raw file bytes, so keep formatting unchanged when checking hashes. Each live run registers new fictional cases.
