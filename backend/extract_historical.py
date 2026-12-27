"""Rebuild the historical extracts from the specific archived PDF layouts."""
import hashlib
import json
import re
from pathlib import Path

import fitz

DATA = Path(__file__).resolve().parents[1] / "data"
URLS = {
    "ipc": "https://cdn.ncw.gov.in/wp-content/uploads/2022/12/THEINDIANPENALCODE1860_0.pdf",
    "iea": "https://cdn.ncw.gov.in/wp-content/uploads/2022/12/THEINDIANEVIDENCEACT1872_0.pdf",
    "crpc": "https://shillongpolice.gov.in/Indian_Penal_Law_Acts/02_The_Code_of_Criminal_Procedure_1973.pdf",
    "arnesh": "https://api.sci.gov.in/jonew/judis/41736.pdf",
    "lalita": "https://api.sci.gov.in/jonew/judis/40960.pdf",
    "arjun": "https://api.sci.gov.in/supremecourt/2017/39058/39058_2017_34_1501_22897_Judgement_14-Jul-2020.pdf"
}
ACTS = {
    "ipc": ("Indian Penal Code, 1860", 1860, 45, 16,
            "82 84 96 97 299 300 302 304 319 320 339 378 379 390 391 415 420 499 503"),
    "iea": ("Indian Evidence Act, 1872", 1872, 1, 10,
            "24 25 26 27 45 62 63 65A 65B 101 102 106 118"),
    "crpc": ("Code of Criminal Procedure, 1973", 1974, 2, 1,
             "41 50 57 154 155 161 164 167 438 482"),
}
CASES = {
    "arnesh": ("Arnesh Kumar v. State of Bihar & Anr.", "Criminal Appeal No. 1277 of 2014",
               "2014-07-02", 17, 20, "Our endeavour", "We direct"),
    "lalita": ("Lalita Kumari v. Govt. of U.P. & Ors.", "Writ Petition (Criminal) No. 68 of 2008",
               "2013-11-12", 90, 92, "Conclusion/Directions:", None),
    "arjun": ("Arjun Panditrao Khotkar v. Kailash Kushanrao Gorantyal & Ors.",
              "Civil Appeal Nos. 20825-20826 of 2017", "2020-07-14", 80, 82, "72.", None),
}


def source(key, folder):
    path = DATA / folder / (key + ".pdf")
    return {"source": URLS[key], "pdf_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "jurisdiction": "India", "code": key.upper()}, fitz.open(path)


def statute(key):
    name, year, number, start, selected = ACTS[key]
    meta, pdf = source(key, "statutes")
    pattern = r"Section (\d+[A-Z]?) -" if key == "crpc" else r"\[?(\d+[A-Z]?)\. "
    current = None
    parts = {}
    with pdf:
        for page in pdf:
            if page.number + 1 < start:
                continue
            for block in page.get_text("dict")["blocks"]:
                for line in block.get("lines", []):
                    # NCW copies use smaller type for amendment footnotes.
                    text = "".join(s["text"] for s in line["spans"] if s["size"] >= 10.5).strip()
                    if not text or text == str(page.number + 1):
                        continue
                    match = re.match(pattern, text)
                    if match:
                        current = match[1]
                    if re.match(r"STATE AMENDMENT|CHAPTER [IVX]+|_{4,}|Of Fraudulent Deeds", text):
                        current = None
                    if current in selected.split():
                        parts.setdefault(current, []).append((page.number+1, text))
    for n in selected.split():
        lines = parts[n]
        body = " ".join(" ".join(t for _, t in lines).split())
        body = re.split(r"STATE AMENDMENT|CHAPTER [IVX]+|_{4,}", body)[0].strip()
        if key == "ipc":
            body = re.sub(r" Illustrations?(?: —“?)?", "", body)
        yield {"text": body, "metadata": {**meta, "document_id": f"in-{key}-s{n}",
               "case_name": name, "citation": f"{name}, section {n}", "section": n,
               "year": year, "act_number": number, "document_type": "Statute",
               "edition": "Historical extract, smaller-type notes and illustrations may be omitted; consolidation date unverified",
               "page_start": lines[0][0], "page_end": lines[-1][0]}}


def judgment(key):
    name, docket, date, first, last, begin, end = CASES[key]
    meta, pdf = source(key, "landmark_cases")
    pages = []
    with pdf:
        for n in range(first, last+1):
            lines = pdf[n-1].get_text().strip().splitlines()
            if lines[-1].strip() != str(n):
                raise ValueError((key, n))
            pages.append(re.sub(r"^Page \d+ JUDGMENT ", "", " ".join(" ".join(lines[:-1]).split())))
    text = " ".join(pages)
    text = text[text.index(begin):]
    if end:
        text = text[:text.index(end)].strip()
    return {"text": text, "metadata": {**meta, "case_name": name, "document_id": "sc-"+key,
            "court": "Supreme Court of India", "document_type": "Judgment",
            "citation": f"{docket}, Supreme Court of India, {date}", "decision_date": date,
            "year": int(date[:4]), "page_start": first, "page_end": last}}


if __name__ == "__main__":
    rows = [row for key in ACTS for row in statute(key)] + [judgment(k) for k in CASES]
    (DATA / "historical.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
