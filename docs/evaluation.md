# LegalArena evaluation protocol 1.0

> Reading guide. The original protocol and historical case index follow. For execution use the [runner](evaluation-runner.md), [scoring definitions](evaluation-metrics.md) and [campaign procedure](evaluation-campaign.md). See [research history](research.md) for completed evidence and limits.

![Evaluation workflow](assets/diagrams/09-evaluation.svg)

## Scope and freeze

The [v1.0.0 benchmark](../data/benchmarks/v1/manifest.json) measures agreement with a specific Supreme Court holding on a documented record. It is an educational historical benchmark. It cannot establish current law, predict litigation or certify professional competence.

The sample is purposive. It covers 4 procedure, 4 criminal offence, 4 evidence, 5 constitutional and 3 bail questions. Six basic cases test direct rules, eight intermediate cases require factual application and six advanced cases involve exceptions, competing grounds or timing. These are curator estimates. All judgments come from one court. Similar doctrines recur, particularly temporary dispossession and arrest safeguards.

Use LA-001 through LA-005 for development only. Four already have indexed judgment records and the fifth tests a reference on bail. Reserve LA-006 through LA-020 for the primary report. Do not tune on those cases, select successful reruns or move failed cases into development. Holdout means excluded from tuning by protocol. The files are readable in this repository and public decisions may be in model training data. A future revision after exposure needs a fresh holdout for claims of unseen performance.

## Artifact boundaries

- [Inputs](../data/benchmarks/v1/cases.jsonl) contain neutral summaries and supplied provisions. Use only BenchmarkInput.to_case() for registration. Keep the join key outside model context. Use separate sessions and fresh memory for each run.
- [References](../data/benchmarks/v1/references.jsonl) contain the exact question polarity, issue, actual court order, minimum reasoning points, a material error example and relevant provisions. The listed provisions are supplied hints shared with the input. This measures assisted legal application. It does not test unaided selection of applicable law.
- [Source register](../data/benchmarks/v1/sources.jsonl) links each target to a public court PDF and local bytes, short case name, reported citation or docket, date, document ID and one-based PDF pages for facts and holding. Paths start at the repository root. The first four reuse existing files. Other IDs are archival and do not imply retrieval coverage.
- Keep references, the register, this index and archived PDFs out of agent prompts, strategy memory and automatic ingestion. The offline scorer joins them after final outputs are sealed. Retain public submissions, structured verdicts, evidence IDs and aggregate diagnostics only. Never collect hidden reasoning or export private search queries between parties.

The curator checked identity, facts, majority holding and disposition against the linked judgments. Summaries compress the record to one question. Page lists are reading guides. A judgment supports the historical answer. Statutory labels are issue annotations, without separate verification of every historical statute edition. Independent legal review remains outstanding. A reviewer should check polarity, material omissions, qualifications and page references before publication. Record disagreements and resolutions separately. Version any correction with an explicit change log and new hashes. Preserve the prior version for comparisons.

From backend run `python -m pytest -q tests/test_benchmark_v1.py`. The manifest hashes the three LF-encoded JSONL files. The register hashes raw PDF bytes. These checks detect drift relative to the manifest. They do not prove legal accuracy.

## Trial design for subsequent phases

1. Before running, map provisions to corpus IDs and historical versions, audit target overlap and duplicates, and freeze relevance judgments, corpus hash, code revision, prompts, provider/model versions, sampling settings, seeds where supported, timeout and retry policy. Record missing sources. Never silently substitute modern legislation.
2. Primary open-book runs use the same frozen application corpus across providers. Report target availability and actual retrieval separately. A retrieved target can reveal the answer. Measure that effect in a secondary paired experiment on development cases LA-001 to LA-004, excluding the target, duplicates, later authorities and unknown-date material before retrieval. If historical filtering cannot be verified, mark the experiment unavailable.
3. Run three rounds with both AI advocates under the same rules. Assign one side the affirmative position and the other the negative, independent of party names. Record the mapping. Use three fresh trials per case per provider, with the first predesignated for primary metrics. Use all three for stability. Run a separate side swap for fairness and measure answer flips after remapping. Never pool development with holdout or combine providers.
4. Preserve incomplete trials as errors, timeouts, abstentions or ambiguous decisions. No quality-based retries. Report counts, denominators, paired per-case differences and raw failures. A single holdout changes accuracy by 6.67 percentage points. Avoid broad rankings from small subgroup differences.

## Scoring rules

| Measure | Predefined calculation |
| --- | --- |
| Verdict accuracy | Match the final answer to the exact yes/no proposition. Divide correct first runs by all 15 assigned holdouts. Missing or contradictory answers receive no credit. Also report completion and accuracy among decisive outputs. Always answering no scores 8/15. |
| Substantive agreement | Separately count correct answers addressing both required points without the critical error. Accept equivalent wording. Compare any claimed court remedy with the actual order and flag contradictions. An appeal outcome alone cannot resolve a proposition. |
| Argument quality | Blind reviewers to provider and side identity. For each public submission score issue identification, rule support, fact application, direct engagement and clarity of conclusion from 0 absent or wrong, 1 partial, 2 specific and supported. Opening engagement can anticipate an objection. Sum to 10, average within side then case, then across cases. Report missing submissions and reviewer disagreements. |
| Retrieval relevance | For each side and round deduplicate ranked evidence by authority. Precision@5 is relevant hits divided by five, counting empty slots as misses. Recall@5 divides hits by the frozen eligible relevant set. Report empty sets as unavailable and list coverage gaps. Average by case. Score target hits separately. |
| Citation correctness | Audit every public claim and citation pair against the submitting agent's retrieved passages for identity, applicable version and substantive support. Divide fully supported pairs by all pairs. Report fabricated, unretrieved and misapplied citations separately, plus uncited legal claims. Zero citations gives undefined precision. |
| Judge consistency | Count cases with three decisive identical proposition answers over all assigned cases. Separately report unstable answers, missing repeats and side swap changes. Agreement can coexist with error. |

The [Phase 18.3 audit](benchmark-audit-v1.md) records initial coverage. The [Phase 18.3.1 comparison](benchmark-audit-v1-remediated.md) details the revised index, date limitations and two source overlaps for isolated statutory quotations. The [Phase 18.4 runner](evaluation-runner.md) records public trials. The [Phase 18.5 scorer](evaluation-metrics.md) computes all seven measures and reports review gaps. The [campaign guide](evaluation-campaign.md) covers reviewer calibration, provider comparisons and the evaluation dashboard.

## Judgment index for evaluators

| ID | Official judgment | Date | Area | Holding pages |
| --- | --- | --- | --- | --- |
| LA-001 | [Lalita Kumari v Government of Uttar Pradesh](https://api.sci.gov.in/jonew/judis/40960.pdf) | 2013-11-12 | procedure | 90, 91, 92, 93 |
| LA-002 | [Arnesh Kumar v State of Bihar](https://api.sci.gov.in/jonew/judis/41736.pdf) | 2014-07-02 | procedure | 17, 18, 19, 20, 21 |
| LA-003 | [Arjun Panditrao Khotkar v Kailash Kushanrao Gorantyal](https://api.sci.gov.in/supremecourt/2017/39058/39058_2017_34_1501_22897_Judgement_14-Jul-2020.pdf) | 2020-07-14 | evidence | 74, 75, 80, 81, 82, 83 |
| LA-004 | [Baldev Singh v State of Haryana](https://api.sci.gov.in/jonew/judis/33193.pdf) | 2008-12-01 | evidence | 8, 9, 10, 11 |
| LA-005 | [Sushila Aggarwal v State (NCT of Delhi)](https://api.sci.gov.in/supremecourt/2017/28027/28027_2017_3_1501_20088_Judgement_29-Jan-2020.pdf) | 2020-01-29 | bail | 126, 127, 128, 129, 133 |
| LA-006 | [Sakiri Vasu v State of Uttar Pradesh](https://api.sci.gov.in/judgment/judis/29986.pdf) | 2007-12-07 | procedure | 4, 5 |
| LA-007 | [Satender Kumar Antil v Central Bureau of Investigation](https://api.sci.gov.in/supremecourt/2021/27955/27955_2021_5_1505_36261_Judgement_11-Jul-2022.pdf) | 2022-07-11 | procedure | 83, 84, 85 |
| LA-008 | [K.N. Mehra v State of Rajasthan](https://api.sci.gov.in/jonew/judis/674.pdf) | 1957-02-11 | offences | 6, 7, 8 |
| LA-009 | [Pyare Lal Bhargava v State of Rajasthan](https://api.sci.gov.in/jonew/judis/3730.pdf) | 1962-10-22 | offences | 6, 7 |
| LA-010 | [Hridaya Ranjan Prasad Verma v State of Bihar](https://api.sci.gov.in/jonew/judis/20323.pdf) | 2000-03-31 | offences | 5, 6 |
| LA-011 | [Virsa Singh v State of Punjab](https://api.sci.gov.in/jonew/judis/552.pdf) | 1958-03-11 | offences | 4, 5, 6 |
| LA-012 | [Shambu Nath Mehra v State of Ajmer](https://api.sci.gov.in/jonew/judis/754.pdf) | 1956-03-12 | evidence | 3, 4, 5 |
| LA-013 | [Aghnoo Nagesia v State of Bihar](https://api.sci.gov.in/judgment/judis/2946.pdf) | 1965-05-04 | evidence | 7, 8, 9 |
| LA-014 | [Romesh Thappar v State of Madras](https://api.sci.gov.in/jonew/judis/1245.pdf) | 1950-05-26 | constitutional | 6, 7, 8 |
| LA-015 | [Anuradha Bhasin v Union of India](https://api.sci.gov.in/supremecourt/2019/28817/28817_2019_2_1501_19350_Judgement_10-Jan-2020.pdf) | 2020-01-10 | constitutional | 127, 128, 129, 130 |
| LA-016 | [Amit Sahni v Commissioner of Police](https://api.sci.gov.in/supremecourt/2020/2418/2418_2020_36_1501_24294_Judgement_07-Oct-2020.pdf) | 2020-10-07 | constitutional | 10, 11, 12, 13 |
| LA-017 | [Bijoe Emmanuel v State of Kerala](https://api.sci.gov.in/judgment/judis/8973.pdf) | 1986-08-11 | constitutional | 8, 9, 10, 16 |
| LA-018 | [Kameshwar Prasad v State of Bihar](https://api.sci.gov.in/jonew/judis/3955.pdf) | 1962-02-22 | constitutional | 9, 10, 11 |
| LA-019 | [M. Ravindran v Intelligence Officer, Directorate of Revenue Intelligence](https://api.sci.gov.in/supremecourt/2020/8936/8936_2020_39_1501_24488_Judgement_26-Oct-2020.pdf) | 2020-10-26 | bail | 53, 54, 55, 56 |
| LA-020 | [Dataram Singh v State of Uttar Pradesh](https://api.sci.gov.in/supremecourt/2017/42363/42363_2017_Judgement_06-Feb-2018.pdf) | 2018-02-06 | bail | 7, 8, 9 |
