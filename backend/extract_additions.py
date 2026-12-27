"""Deterministic extracts for the multi-domain benchmark. Reuse the archived PDFs."""
from extract_historical import ACTS, DATA, source, statute, URLS
from extract_statutes import ACTS as NEW, sections
import json

URLS["coi"] = "https://cdnbbsr.s3waas.gov.in/s380537a945c7aaa788ccfcdf1b99b5d8f/uploads/2024/07/20240716890312078.pdf"
URLS["chain"] = "https://api.sci.gov.in/jonew/judis/33193.pdf"


def page(pdf, number):
    return " ".join(pdf[number - 1].get_text().split())


def additions():
    original = ACTS["ipc"]
    try:
        ACTS["ipc"] = (*original[:-1], "403")
        yield from statute("ipc")
    finally:
        ACTS["ipc"] = original
    yield from sections("bns", *NEW["bns"][:3], [40])
    meta, pdf = source("coi", "statutes")
    with pdf:
        first, second = page(pdf, 40), page(pdf, 41)
        rights = first[first.index("19. Protection"):first.index("(c) to form")]
        limits = second[second.index("(2) Nothing"):second.index("(4) Nothing")]
        yield {"text": rights.strip() + " ... " + limits.strip(), "metadata": {
            **meta, "document_id": "in-coi-a19", "case_name": "Constitution of India",
            "section": "19", "citation": "Constitution of India, Article 19(1)(a)-(b), (2)-(3)",
            "edition": "Government of India, as on 1 May 2024, selected clauses",
            "year": 2024, "document_type": "Constitution", "page_start": 40, "page_end": 41}}
    meta, pdf = source("chain", "landmark_cases")
    with pdf:
        first, second = page(pdf, 8), page(pdf, 9)
        text = first[first.index("The conditions precedent"):].removesuffix(" 8") + " " + second.split("13. These")[0]
        yield {"text": text.strip(), "metadata": {
            **meta, "document_id": "sc-chain", "case_name": "Baldev Singh v. State of Haryana",
            "court": "Supreme Court of India", "document_type": "Judgment",
            "citation": "Criminal Appeal No. 320 of 2007, Supreme Court of India, 2008-12-01",
            "year": 2008, "decision_date": "2008-12-01", "page_start": 8, "page_end": 9}}


if __name__ == "__main__":
    (DATA / "additional.jsonl").write_text("".join(json.dumps(r) + "\n" for r in additions()), encoding="utf8")
