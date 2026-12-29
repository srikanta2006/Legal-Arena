# Phase 18.3.1 coverage comparison

The [baseline](benchmark-audit-v1.json) at commit 0886f73 and [revised audit](benchmark-audit-v1-remediated.json) use the same v1.0.0 input files, supplied law hints, question followed by facts, local embeddings and five distinct authorities per probe. The revised run adds a decision-date filter before both search paths and companion passages after ranking. This measures assisted retrieval on known questions. No agent trial or provider comparison took place.

| Diagnostic | Baseline | Revised |
| --- | ---: | ---: |
| Indexed authority records including separate versions | 103 | 125 |
| Independently citable passages | 247 | 288 |
| Provision occurrences with mapped text | 35/62 | 62/62 |
| Cases with all listed labels mapped | 7/20 | 20/20 |
| Development top-five matches among available case–authority pairs | 7/7 | 14/14 |
| Holdout top-five matches among available case–authority pairs | 19/21 | 38/38 |
| Cases missing a checked marker in the leading passage of a retrieved authority | 5 | 1 |
| Cases with a result carrying a later source year | 9 | 7 |
| Development target judgment hits | 4/5 | 3/5 |
| Holdout target judgment hits as judgments | 0/15 | 0/15 |
| Holdout probes retrieving statutory fragments from their own judgment PDF | 0/15 | 2/15 |

The denominator grows when previously missing statutes become available. Multiple clauses of Article 19 count once per case for ranking. The same two previously missed Article 19 matches now rank in the top five. The audit checks selected literal markers and document IDs. It does not measure whether each retrieved argument is legally sufficient, whether all five results are relevant, or how well the model selects laws without supplied hints.

The five earlier first-passage warnings cleared. LA-015 now requests more provisions from an expanded Article 19. Its first passage lacks clause (6). An independently citable companion passage covers that marker. No checked markers remain missing after expansion. The four indexed target judgments remain available in development, even when ranking pushes one outside the top five.

## Sources and boundaries

The [supplement](../data/statutes/supplement.jsonl) keeps PDF hashes, page ranges, URLs and edition notes. It replaces two older records by ID. The seed loader checks PDFs without indexing their full contents.

- The [government CrPC copy](https://narcoordindia.gov.in/narcoordindia/ActsRulesOrders/1656000338-3465-DOC-CrPC.pdf) supplies revised arrest provisions and additional investigation and bail sections. Existing IPC and Evidence Act copies supply the supplemental extracts. IPC 354 covers conduct only, without the amended penalty. Evidence Act 3 covers the definition of proof.
- The [Constitution PDF](https://cdnbbsr.s3waas.gov.in/s380537a945c7aaa788ccfcdf1b99b5d8f/uploads/2024/07/20240716890312078.pdf) supplies Articles 19, 21, 25 and 226. Selected historical Article 19 clauses use the amendment notes on pages 40–41. The original speech clauses come from a [separate Supreme Court record](https://api.sci.gov.in/judgment/judis/1244.pdf), page 4. Historical reconstructions need independent review.
- The additional central provisions come from the [National Commission for Women](https://cdn.ncw.gov.in/wp-content/uploads/2023/06/THEDOWRYPROHIBITIONACT1961_0.pdf), [Department of Revenue](https://dor.gov.in/files/inline-documents/NDPS_1985.pdf), [Indian High Commission](https://hcikl.gov.in/pdf/Prevention_Insults_National_Honour_Act1971_%28English%29.pdf) and [Department of Telecommunications](https://eservices.dot.gov.in/sites/default/files/circular-notifications/temporary-suspension-of-telecom-services-public-emergency-or-public-safety-rules-2017.pdf).
- LA-014 and LA-018 include only the statutory fragment quoted on page 4 of the [Madras judgment](https://api.sci.gov.in/jonew/judis/1245.pdf) and the rule quoted on page 2 of the [Bihar judgment](https://api.sci.gov.in/jonew/judis/3955.pdf). The loader pins both fragments by digest. No holdings or case narratives are included in these records. Their source URLs and paths identify the targets. Count both as overlaps in a source-disjoint evaluation. Exclude both along with matching targets in any such run.

## Historical limitations

The audit passes the decision date as retrieval metadata. It does not insert the date or expected outcome into the query. The application can opt in through the retriever's as_of argument. Undated trials retain ordinary search without superseded Article 19 variants.

No returned authority fell outside encoded date bounds. Seven probes still returned extracts carrying a 2024 Constitution publication year. The date filter uses known provision bounds, exact judgment dates and otherwise a provisional enactment-year fallback. A date match cannot independently verify the consolidation of a statute. Strict dates exclude statutory records without verified intervals. This snapshot certifies no complete historical statute set. The two state rules and reconstructed versions are priorities for external review. Do not describe these results as a blind estimate of generalization after this audit informed retrieval changes.

## Reproduction

From backend with the existing local dependencies and Chroma configuration, run the following in order. The first command upserts the curated seed into the configured collection. The audit refuses to proceed on stale or extra chunks. The baseline JSON remains unchanged.

```powershell
python -m app.rag.seed
python audit_benchmark.py
python -m pytest -q tests
```
