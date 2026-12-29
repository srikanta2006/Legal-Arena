# Phase 18.3 benchmark validation and retrieval audit

**Decision** — The frozen inputs pass structural validation. The corpus supports a diagnostic open-book run with disclosed gaps. No case has independently verified decision-date editions for all provisions. Do not describe the results as a historically controlled trial.

## Reproduce

From backend, use the existing locally seeded Chroma collection and local default embeddings. Run `python audit_benchmark.py` and then `python -m pytest -q tests`. The [snapshot](benchmark-audit-v1.json) includes the manifest digest and a digest of indexed IDs, metadata and text. Compare these before comparing results. The index digest excludes vector bytes. The audit fails on seed/index drift and never calls ingestion or an LLM.

Each probe sends the legal question, a newline and the facts through hybrid retrieval with the supplied laws and five distinct authorities. No party memory, private query or reference field enters retrieval. The script checks literal source and reference leakage, file digests, page bounds, IDs and joins. It cannot detect every paraphrase, pretrained knowledge or legal annotation error. It flags target identities by ID, PDF hash, URL, normalized title or citation. An identity hit signals exposure risk even if the retrieved passage omits the order.

## Findings at the baseline

The 103 seed authorities match all 247 indexed chunks, including metadata. No literal leakage was detected in the trial payloads. The archive contains 20 judgments. Only four target judgments are in this index, all in development.

| Diagnostic | Development | Holdout |
| --- | ---: | ---: |
| Cases with all listed labels mapped | 2/5 | 5/15 |
| Mapped provision occurrences | 7/14 | 28/48 |
| Available authority IDs found in top five, counted per case | 7/7 | 19/21 |
| Target judgment in top five | 4/5 | 0/15 |
| At least one later-year result | 1/5 | 8/15 |

Mapping counts each requested provision per case. It checks section IDs and selected clause markers in the full seed extract. A mapped label can still have the wrong historical version. Retrieval counts a single Article 19 document only once per case. These aggregate probes use explicit law hints. They are separate from the later per-round evaluation metrics.

- **22 absent occurrences across 19 labels** include IPC 23, 24, 354 and 498A, CrPC 41A, 156(3), 170, 437(3) and 439, Evidence Act 3, Constitution Articles 21, 25(1) and 226, and six special or state law labels. The JSON lists every gap by case. LA-007 and LA-020 have no mapped statutory authority.
- **Four missing wording occurrences** affect the arrest-necessity test for LA-002 and LA-007 and Article 19(1)(g) and (6) for LA-015. The stored section 41(1)(b) concerns house-breaking implements. The Article 19 extract omits the trade clauses.
- **One incompatible edition** affects LA-014. The supplied question explicitly requires original Article 19(2). The indexed text is a selected 2024 version. Other historical extracts lack verified effective intervals. A later metadata year flags potential contamination. An earlier enactment year cannot establish applicable wording.
- **Two ranking misses** affect LA-016 and LA-018. Both missed the available Article 19 document. The legislation parser recognises “Constitution of India” and “COI” but does not recognise the supplied “Constitution Article” form. The five constitutional probes all returned later-year material. Test alias handling on separate fixtures before changing retrieval.
- **Five passage warnings** affect LA-003, LA-006, LA-011, LA-014 and LA-019. The first chunk for a selected document lacks a clause marker present in the full extract. Expanded context may recover it. A marker alone cannot establish substantive support.

## Controls for the next run

Keep every holdout in the denominator. Report availability, passage support and target exposure alongside outcomes. Do not add archived targets to improve the score. Version any corpus repair separately, verify effective dates and rerun the identical probes. Test broader constitutional names, historical filtering and clause selection on independent fixtures. Exclude unknown editions from a date-controlled experiment until verified. Preserve this baseline before refreshing the generated snapshot.
