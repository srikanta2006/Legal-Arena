# Legal retrieval and evidence verification

[Architecture](architecture.md) / Legal RAG · [Coverage audit](benchmark-audit-v1-remediated.md)

Retrieval supplies candidate passages. Separate checks ask whether a citation belongs to the retrieved set and whether its passage supports the proposed assertion. A strong search match alone answers neither question.

## Local statutory corpus

![From PDFs and manifests to Chroma](assets/diagrams/05-ingestion.svg)

The [seed loader](../backend/app/rag/seed.py) reads [sections](../data/statutes/sections.jsonl), [historical material](../data/historical.jsonl), [additional authorities](../data/additional.jsonl) and the [supplement](../data/statutes/supplement.jsonl) in order. The supplement can replace the specifically approved CrPC section 41 and Constitution article 19 records. Ordinary duplicate IDs fail.

**Effective inventory at Phase 21** — 125 records, 19 distinct source PDF digests and 288 indexed passages. Counts include separate versions. They do not represent complete Acts.

| Material | Effective record count |
| --- | ---: |
| Bharatiya Nyaya Sanhita (BNS) | 27 |
| Bharatiya Nagarik Suraksha Sanhita (BNSS) | 15 |
| Bharatiya Sakshya Adhiniyam (BSA) | 13 |
| Indian Penal Code (IPC) | 24 |
| Code of Criminal Procedure (CrPC) | 15 |
| Indian Evidence Act (IEA) | 14 |
| Constitution of India | 7 |
| Additional records under DPA, NDPS, TELECOM, BIHAR and MADRAS | 5 |
| Selected judgments under ARNESH, LALITA, ARJUN, CHAIN and HONOUR | 5 |

Each manifest record has `text` and `metadata`. Inspect an adjacent record of the same type for the exact fields. Retain the stable document ID, citation, name, code, jurisdiction, document type, source URL, PDF digest, dates or edition, page range and provision or judgment details. The [splitter](../backend/app/rag/ingest.py) copies metadata and adds chunk index and `document_id:chunk:index` identity. Defaults are 1,000 characters and 200 characters of overlap. Chroma's default local embedding function uses MiniLM.

The curated manifests are a trust boundary. The seed verifies file digests and approved paths, not the accuracy of human extraction. Historical copies may have uncertain consolidation dates. Read the underlying [statutes](../data/statutes) or [judgments](../data/landmark_cases) for omitted illustrations, qualifications and context. Later amendments or subsequent treatment may be missing.

## Legislation-aware hybrid retrieval

![Retrieval and support checks](assets/diagrams/06-retrieval.svg)

1. [Legislation rules](../backend/app/rag/legislation.py) interpret supplied law labels and explicit citations. Apply [temporal constraints](../backend/app/rag/temporal.py) when a decision date is provided. Normal interactive trials do not inherit the historical benchmark date.
2. [Retrieval](../backend/app/rag/retriever.py) asks Chroma for up to four times the requested number of candidates. The lexical path scores eligible passages with BM25.
3. [Fusion](../backend/app/rag/hybrid.py) adds **2 / (2 + dense rank)** and **1 / (2 + lexical rank)** using one-based ranks. A missing ranking contributes zero. Explicit pins and clause preferences can move authorities ahead of the fused order.
4. Select distinct document IDs up to the requested count, normally five. Depending on the caller, add better clause matches, neighbouring judgment chunks or all eligible passages for selected IDs. Expanded passages can exceed five without adding new authorities.
5. Preserve every chunk's identity. An empty or irrelevant result does not justify inventing a rule. Inspect the evidence panel and compare the premise against the text.

## Citation verification

[The citation catalog](../backend/app/rag/citations.py) rebuilds trusted records from the curated seed. Turn-local allowlists constrain the advocate's selectable chunk IDs. A different text, forged metadata, unknown ID or detected inline citation can prevent publication. Backend reconstruction supplies public source fields. The judge's candidate evidence comes from public citations across rounds. An advocate cannot borrow the opponent's private retrieval list.

## Semantic review before publication

[Claim review](../backend/app/rag/claims.py) checks the assertion against allowed evidence and, where supplied, the case record. Passage identity, matching excerpts and consistency matter independently. [Courtroom checks](../backend/app/agents/courtroom.py) also examine the application and unsupported inferences. Eligible failures can trigger bounded regeneration. A rejected draft is withheld. Models can miss a subtle exception or reject a valid argument. Neither a verified digest nor a successful model check establishes the current state of law.

## Adding a source safely

1. Work on a branch. Confirm permission to use the document and identify the original edition. Store its PDF under the appropriate corpus directory. Preserve the source URL and page references.
2. Compute the digest with `Get-FileHash -Algorithm SHA256 <file>` in PowerShell or `shasum -a 256 <file>` on macOS. Record lowercase hexadecimal text. Verify extraction against the PDF, especially provisos, dates and subsection boundaries.
3. Add the selected passage and metadata to the appropriate JSONL manifest. Use an unused stable ID. For a new code, explicitly extend the loader allowlist and path handling, legislation aliases and relevant rule mappings. Add positive and wrong-legislation tests. A new PDF alone has no effect.
4. Keep benchmark judgments out of retrieval. The existing two quotation-only exceptions in the seed have exact text hashes and require separate leakage review. Never import a holdout answer as a new rule.
5. Choose a fresh `CHROMADB_DIR` and run `python -m app.rag.seed` from `backend`. Upserts do not remove obsolete chunk IDs. Rebuild after changing corpus membership, embeddings or splitting. Restart the API to refresh the trusted catalog.
6. Compare expected authority IDs, page ranges and text in the returned passages. Run the tests below. A changed index should fail a frozen fingerprint comparison. Review differences and create a versioned audit before adopting it for evaluation. Preserve the old audit and collection for reproduction.

The extraction scripts in `backend` are layout-specific authoring tools. Regeneration may rewrite manifests and requires separate PDF tooling such as PyMuPDF. Standard installation uses the reviewed manifests directly.

## Retrieval smoke test

```sh
python evaluate_rag.py
python -m pytest -q tests/test_boundary_integrity.py tests/test_claims.py
```

Use [live-index tests](testing.md) for the 20-case inspection and target exclusion probes. The [revised audit](benchmark-audit-v1-remediated.md) reached 62/62 mapped provision occurrences and 38/38 available holdout authority pairs within the top five with supplied hints. Two holdout searches found statutory quotations originating from their target PDF. These are exposure diagnostics. See [research](research.md) before interpreting the numbers.
