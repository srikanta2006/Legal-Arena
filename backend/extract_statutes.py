from pathlib import Path
import fitz, re, hashlib, json

ROOT = Path(__file__).resolve().parents[1] / "data" / "statutes"
ACTS = {
    "bns": ("Bharatiya Nyaya Sanhita", 45, 250883, [20,21,22,23,34,35,37,38,100,101,103,105,106,114,116,126,127,303,304,308,309,310,316,318,351,356]),
    "bnss": ("Bharatiya Nagarik Suraksha Sanhita", 46, 250884, [35,38,47,48,58,173,174,175,180,183,187,478,479,480,482]),
    "bsa": ("Bharatiya Sakshya Adhiniyam", 47, 250882, [22,23,26,39,57,58,61,62,63,104,105,109,124]),
}

def sections(code, name, act, gazette, selected):
    pdf = ROOT / f"{code}.pdf"
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    with fitz.open(pdf) as doc:
        title = " ".join(doc[0].get_text().split())
        if f"THE {name.upper()}, 2023 NO. {act} OF 2023" not in title or str(gazette) not in title:
            raise ValueError(pdf)
        blocks = [(page.number+1, " ".join(b[4].split())) for page in doc
                  for b in page.get_text("blocks") if 112 < b[0] < 480 and b[1] > 76]
    starts = {}
    for i, (_, text) in enumerate(blocks):
        match = re.match(r"^(\d+)\.\s", text)
        if match:
            starts.setdefault(int(match[1]), i)
    for n in selected:
        part = blocks[starts[n]:starts[n+1]]
        body = " ".join(t for _, t in part)
        # Exclude marginal group headings belonging to the next section.
        body = re.sub(r" Of (criminal force and assault|robbery and dacoity|receiving stolen property|breach of contract to attend on and supply wants of helpless person)$", "", body)
        if not body.endswith(".") or "GAZETTE OF INDIA" in body:
            raise ValueError((code, n))
        yield {"text": body, "metadata": {
            "document_id": f"in-2023-{act}-s{n}",
            "case_name": f"{name}, 2023",
            "citation": f"{name}, 2023, section {n}",
            "section": str(n), "act_number": act, "code": code.upper(),
            "year": 2023, "jurisdiction": "India", "document_type": "Statute",
            "edition": "As enacted, 25 December 2023",
            "source": f"https://egazette.gov.in/WriteReadData/2023/{gazette}.pdf",
            "pdf_sha256": digest, "page_start": part[0][0], "page_end": part[-1][0],
        }}


if __name__ == "__main__":
    records = [row for key, spec in ACTS.items() for row in sections(key, *spec)]
    (ROOT / "sections.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records),
        encoding="utf-8",
    )
