# RAG Pipeline Design - LegalArena

Retrieval-Augmented Generation (RAG) is central to ensuring grounded legal arguments.

## Architecture
- **Ingestion**: Documents are parsed, cleaned, chunked, and enriched with metadata (e.g., citation, section, court).
- **Embedding**: Configurable embedding models transform legal text into vector representations.
- **Storage**: ChromaDB is used as the vector database for storing and querying embeddings.
- **Retrieval**: Independent retrieval interfaces allow Prosecution and Defence to query authorities without exposing their search strategies to each other.

## Local statutory corpus

The starter collection covers 54 selected English sections, not the entire Acts.
Original Gazette PDFs and normalized section text are in data/statutes.
These are the enactments dated 25 December 2023, without subsequent amendments,
commencement checks, or case-specific applicability analysis.

| Gazette PDF | Selected sections |
| --- | --- |
| [BNS](https://egazette.gov.in/WriteReadData/2023/250883.pdf) | 26 |
| [BNSS](https://egazette.gov.in/WriteReadData/2023/250884.pdf) | 15 |
| [BSA](https://egazette.gov.in/WriteReadData/2023/250882.pdf) | 13 |

Run from backend with requirements installed and EMBEDDING_PROVIDER=chroma_default.
Chroma may download its local MiniLM model on first use. No LLM key is needed.
Use the same working directory and embedding configuration when serving the API.

    python -m app.rag.seed
    python evaluate_rag.py
    python -m pytest tests -q

The seed verifies the PDF hashes and upserts stable section/chunk IDs.
Repeated identical imports are safe. For changed chunk settings, changed corpus
membership or different embeddings, use a fresh CHROMADB_DIR to avoid stale entries.
The database is local and ignored by Git. Seeding requires both JSONL files and all nine PDFs. To regenerate it, run python extract_statutes.py
with PyMuPDF installed separately. The extractor assumes the layout of these
specific PDFs. Review section boundaries before extending it.

Each record carries a Gazette URL, edition, PDF checksum, section-level page range,
statute, section, citation and document ID. Chunk IDs and indexes are added on
ingestion. The retriever considers four times the requested number of candidates
and returns at most one chunk per document ID. A long section may require reading
additional chunks in the original source.

## Retrieval smoke test

The live benchmark assumes a dedicated LegalArena collection. It checks returned text
and metadata against the manifest and reports expected-section hits, not legal
correctness. Initial local results were 13/15 first and 14/15 within three,
with no repeated sections. The question about bail before arrest missed BNSS 482.
The 80% top-three floor is a regression check for this small development set.
There is no out-of-scope rejection yet. Missing authorities should not be inferred from nearest matches. This is an educational
research dataset and does not provide professional legal advice.

## Historical statutes and Supreme Court decisions

Run the same seed and evaluation commands above. The expanded collection includes
data/historical.jsonl. Regenerate that file from backend with
`python extract_historical.py` and PyMuPDF. The archived PDFs are complete source
files. The index contains selected extracts only. See backend/extract_historical.py
for the precise section list, source URLs, and judgment excerpt boundaries.

| Source | Indexed material |
| --- | --- |
| Indian Penal Code, 1860 | 19 sections |
| Code of Criminal Procedure, 1973 (Act 2 of 1974) | 10 sections |
| Indian Evidence Act, 1872 | 13 sections |
| Arnesh Kumar v. State of Bihar & Anr. | PDF pp. 17–20, arrest directions |
| Lalita Kumari v. Govt. of U.P. & Ors. | PDF pp. 90–92, para 111 |
| Arjun Panditrao Khotkar v. Kailash Kushanrao Gorantyal & Ors. | PDF pp. 80–82, para 72 |

Historical copies have unverified consolidation dates. Extraction omits some
illustrations, footnotes and state amendments. Judgment excerpts use docket
numbers and dates from the Supreme Court PDFs. They do not incorporate subsequent
orders or later treatment. Consult the source before relying on any passage.

The 30-question unfiltered smoke test found 15 first-place matches and 27 hits
within three. The original questions scored 6/15 first and 14/15 within three
on the mixed index, versus 13/15 and 14/15 with a 2023 year filter. The historical
questions scored 6/12 and 10/12. All three judgment questions ranked first.
The three top-three misses were BNSS 482, IPC 420 and CrPC 57. These are small
development sets. A year filter is a diagnostic comparison only, not a rule for
deciding which statute applies. This vector-only result is the baseline for the hybrid comparison below.

## Legislation-aware hybrid retrieval

Both debate agents receive applicable_laws through the graph. Recognized form
entries take priority over statute names detected in query text. The six
supported Acts accept full names and abbreviations. When no Act is recognized,
the search spans all eras. The system does not decide legal applicability from
dates. Judgments remain eligible, including historical ones. Caller filters
constrain both rankings. Exact recognized code/section pairs are promoted when
indexed. Missing sections may still return related passages.

The retriever combines Chroma and BM25 ranks with weighted reciprocal rank
fusion (dense 2, lexical 1, constant 2), then deduplicates authorities.
BM25 reads the filtered chunks on each request for this small corpus.
Revisit indexing before scaling up. No additional service or package is needed.

Run python evaluate_rag.py from backend for the vector-only baseline and
hybrid comparison on the same 30 development questions. The final paired run
gave 15 vs 19 first-place hits and 27 vs 29 top-three hits. Another run gave
16 vs 20 first-place hits with the same top-three totals. The 15 original
queries do not specify a statute. Supplying BNS, BNSS and BSA in the separate
diagnostic produced 13 first-place and 14 top-three hits. BNSS 482 remained
outside the top three. The fusion weights were tuned on this set, so these
figures are not an independent estimate of performance.

## Citation verification

The server trusts the curated JSONL manifests and checks the associated PDF
hashes when first building its in-process catalog. Restart after changing the
corpus or splitter settings and rebuild the index with matching settings.
Each retrieved chunk must match the catalog by ID, metadata and exact text.
Unknown external records fail closed. The models can select only chunk IDs.
The backend supplies all displayed source fields, including the original chunk
and provenance metadata. The generic analysis derives its statutory list from
these sources. A source-free argument is marked explicitly.

Each advocate has a fresh allowlist per turn. The judge receives only cited
evidence across all rounds, grouped by round and side. Its verdict can select
only those verified IDs. Drafts containing unknown IDs or detected inline citations
abort the turn and stop the debate. SSE emits completed public turns after
validation, never raw model tokens, private strategy memory or exception text.

The prose check recognizes common inline citation formats but cannot recognize
every possible name or paraphrase. Citation identity does not establish whether
a passage supports a claim, is legally applicable, or is up to date. An approved
manifest is a trust boundary, not independent authentication of PDF contents.

Run python -m pytest tests -q for the simulated debate and rejection tests.
Run python evaluate_rag.py for live retrieval and citation membership checks.

## Semantic review before publication

After checking citation identity, LegalArena makes one separate structured call
to the configured chat model for each advocate turn, judge evaluation, verdict
and standalone legal analysis. A completed three-round debate adds ten model
calls. Review input contains the proposed public statements and verified
passages only. Strategy memory, retrieval queries and hidden reasoning are
excluded. The verifier returns classifications, chunk IDs and excerpts only.
The application does not persist reviewer output.

The server numbers statements and requires full ordered coverage. Every legal
claim needs supporting evidence with a contiguous excerpt of at least 20
characters after whitespace normalization. Every selected authority must
support a claim. The round judge can use a subset of the public record since
the parties, not the judge, selected that pool. Factual commentary can pass
without citations. A narrow pattern check rejects some explicit rules mislabeled
as factual. Unsupported or contradicted claims, missing findings, provider
failures, and invalid quotations withhold the turn and end the stream.

An exact substring proves provenance only. Semantic assessment is probabilistic.
The same model can repeat a generation error. This does not verify the truth of
case facts, completeness of the retrieved excerpt or current legal applicability.
The checks may reject valid submissions. No professional legal advice is given.

From backend, run python -m pytest tests -q for offline tests. Run
python evaluate_claims.py for eight live checks using the seeded index and the
configured provider. This sends public examples and excerpts and may cost API
credits. The initial run matched two supported and six unsupported examples.
This is a smoke test, not a general accuracy estimate.
