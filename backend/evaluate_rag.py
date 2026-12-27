"""Live smoke benchmark against the configured persistent Chroma collection."""
from app.rag.retriever import retrieve
from app.rag.citations import evidence, select, CitationError
from app.rag.seed import load_sections
from app.rag.vectorstore import get_vectorstore

QUESTIONS = [
    ("BNS", 303, "What constitutes theft of movable property without consent?"),
    ("BNS", 20, "Can a child below seven years commit an offence?"),
    ("BNS", 22, "Is an act by a person of unsound mind an offence?"),
    ("BNS", 116, "Which injuries amount to grievous hurt?"),
    ("BNS", 310, "When does robbery by five people become dacoity?"),
    ("BNS", 356, "What are the exceptions to defamation?"),
    ("BNSS", 38, "Can an arrested person meet an advocate during interrogation?"),
    ("BNSS", 58, "How long can police detain someone without a warrant before taking them to a magistrate?"),
    ("BNSS", 173, "How can information about a cognizable offence be given electronically to police?"),
    ("BNSS", 482, "Can I apply for bail if I fear arrest for a non-bailable offence?"),
    ("BSA", 23, "Can a confession made to a police officer be proved against the accused?"),
    ("BSA", 39, "When are opinions of experts relevant?"),
    ("BSA", 63, "What certificate is needed for computer output as electronic evidence?"),
    ("BSA", 104, "Who bears the burden of proving facts to establish a legal right?"),
    ("BSA", 124, "Who is competent to testify as a witness in court?"),
]


HISTORICAL = [
    ("IPC", 378, "What constitutes theft of movable property without consent under the IPC?"),
    ("IPC", 84, "IPC exception for a person of unsound mind"),
    ("IPC", 320, "Under the Indian Penal Code which injuries amount to grievous hurt?"),
    ("IPC", 420, "IPC cheating and dishonestly inducing delivery of property"),
    ("CRPC", 154, "What does the CrPC say about recording information in cognizable cases?"),
    ("CRPC", 57, "Under CrPC how long can police keep an arrested person before a magistrate?"),
    ("CRPC", 438, "CrPC direction for grant of bail to a person apprehending arrest"),
    ("CRPC", 482, "Inherent powers of the High Court to prevent abuse of process under CrPC"),
    ("IEA", 25, "Can a police confession be proved against an accused under the Indian Evidence Act?"),
    ("IEA", "65B", "Indian Evidence Act admissibility of computer output as electronic records"),
    ("IEA", 101, "Under the Indian Evidence Act who bears the burden of proof for facts asserted?"),
    ("IEA", 45, "Indian Evidence Act relevance of expert opinions"),
]
JUDGMENTS = [
    ("ARNESH", "", "Supreme Court directions to prevent automatic arrests in Section 498A cases"),
    ("LALITA", "", "Is registration of FIR mandatory when information discloses a cognizable offence?"),
    ("ARJUN", "", "Supreme Court clarification of Anvar on the certificate for electronic evidence"),
]


def verify_index():
    records = {r["metadata"]["document_id"]: r for r in load_sections()}
    stored = get_vectorstore().get(include=["documents", "metadatas"])
    seen = set()
    for key, text, meta in zip(stored["ids"], stored["documents"], stored["metadatas"], strict=True):
        doc_id = meta["document_id"]
        source = records[doc_id]
        if (key != meta["chunk_id"] or not text or text not in source["text"]
                or not source["metadata"].items() <= meta.items()):
            raise ValueError(f"Source mismatch for {key}")
        seen.add(doc_id)
    if seen != records.keys():
        raise ValueError(f"Missing authorities: {records.keys() - seen}")
    print(f"Verified {len(stored['ids'])} chunks from {len(seen)} authorities")


def evaluate(questions=QUESTIONS, filters=None, *, hybrid=True, laws=None):
    sources = {r["metadata"]["document_id"]: r for r in load_sections()}
    hits = first = duplicates = 0
    for code, section, question in questions:
        results = retrieve(question, filters=filters, top_k=3, hybrid=hybrid, applicable_laws=laws)
        allowed = evidence(results)
        for key, source in allowed.items():
            if select([key], allowed) != [source]:
                raise ValueError("Incorrect citation resolution")
        outside = next(r for r in sources if all(s.document_id != r for s in allowed.values()))
        try:
            select([outside + ":chunk:0"], allowed)
        except CitationError:
            pass
        else:
            raise ValueError("Accepted an authority outside the retrieval set")
        labels = []
        for doc in results:
            meta = doc.metadata
            row = sources[meta["document_id"]]
            if not row["metadata"].items() <= meta.items() or doc.page_content not in row["text"]:
                raise ValueError(f"Incorrect source for {question}")
            labels.append(meta["code"] + meta.get("section", ""))
        expected = code + str(section)
        first += labels[:1] == [expected]
        hits += expected in labels
        duplicates += len(labels) - len(set(labels))
        print(expected, labels)
    print(f"Top 1: {first}/{len(questions)}, top 3: {hits}/{len(questions)}, repeated sections: {duplicates}")
    return first, hits


if __name__ == "__main__":
    verify_index()
    groups = (QUESTIONS, HISTORICAL, JUDGMENTS)
    for hybrid in (False, True):
        print("Hybrid with legislation detection" if hybrid else "Previous vector-only baseline")
        scores = [evaluate(group, hybrid=hybrid) for group in groups]
        total = sum(map(len, groups))
        first, hits = map(sum, zip(*scores))
        print(f"Combined top 1: {first}/{total}, top 3: {hits}/{total}")
    print("Diagnostic: 2023 legislation supplied as case context")
    evaluate(QUESTIONS, laws=["BNS", "BNSS", "BSA"])
    if hits < 0.8 * total:
        raise SystemExit("Retrieval below 80% hit rate at 3")
