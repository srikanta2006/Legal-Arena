"""Resolve only explicit statute names. Never infer applicability from dates."""
import re

NAMES = {
    "COI": r"constitution(?: of india)?",
    "DPA": "dowry prohibition act",
    "HONOUR": "prevention of insults to national honour act",
    "NDPS": "ndps act|narcotic drugs and psychotropic substances act",
    "TELECOM": r"temporary suspension of telecom services(?: \(public emergency or public safety\))? rules",
    "BIHAR": r"bihar government servants[’']? conduct rules",
    "MADRAS": r"madras maintenance of public order act(?:,? 1949)?",
    "IPC": "indian penal code",
    "CRPC": "code of criminal procedure",
    "IEA": "indian evidence act",
    "BNS": "bharatiya nyaya sanhita",
    "BNSS": "bharatiya nagarik suraksha sanhita",
    "BSA": "bharatiya sakshya adhiniyam",
}
SEPARATOR = r"\.?\s*"
PATTERNS = {
    code: re.compile(rf"\b(?:{name}|{SEPARATOR.join(code)})\b", re.I)
    for code, name in NAMES.items()
}
# Internal labels such as HONOUR and BIHAR also occur in ordinary narratives.
for code in ("HONOUR", "BIHAR", "MADRAS", "TELECOM"):
    PATTERNS[code] = re.compile(rf"\b(?:{NAMES[code]})\b", re.I)
NUMBER = r"(\d{1,3}[a-z]?)\b"


def references(text):
    codes, sections = set(), set()
    for code, pattern in PATTERNS.items():
        for match in pattern.finditer(text):
            codes.add(code)
            after = re.match(r"[\s.:,-]*(?:s(?:ec(?:tion)?)?\.?\s*|article\s*|rule\s*|§\s*)?" + NUMBER,
                             text[match.end():], re.I)
            before = re.search(r"(?:\bs(?:ec(?:tion)?)?\.?\s*|article\s*|§\s*)" + NUMBER +
                               r"\s+(?:of\s+(?:the\s+)?)?$", text[:match.start()], re.I)
            if after or before:
                sections.add((code, (after or before)[1].upper()))
            elif code == "TELECOM" and re.match(r"\s*,?\s*2017\b", text[match.end():]):
                sections.add((code, "2"))
    return codes, sections


def scope(query, laws, filters, *, pin_supplied=True):
    declared, pins = references("; ".join(laws))
    mentioned, refs = references(query)
    codes = declared or mentioned
    if len(codes) == 1 and mentioned <= codes:
        for number in re.findall(r"(?:\bsec(?:tion)?\.?\s+|§\s*)" + NUMBER, query, re.I):
            refs.add((next(iter(codes)), number.upper()))
    if not codes:
        return filters, set()
    allowed = {"$or": [{"code": {"$in": sorted(codes)}}, {"document_type": "Judgment"}]}
    where = {"$and": [filters, allowed]} if filters else allowed
    return where, {pair for pair in (pins | refs if pin_supplied else refs) if pair[0] in codes}


def clause_requests(laws):
    """Bind explicit subdivisions to a single authority, never to the whole query."""
    result = {}
    for law in laws:
        _, pairs = references(law)
        for pair in pairs:
            match = re.search(r"\b" + re.escape(pair[1]) +
                              r"\s*((?:\([\da-z-]+\)\s*)+|firstly|secondly|thirdly|fourthly)",
                              law, re.I)
            if match:
                tokens = re.findall(r"\([\da-z-]+\)|\w+", match[1].lower())
                result.setdefault(pair, []).append(tokens)
    return result


def authority_key(meta):
    return meta.get("code"), str(meta.get("section", "")).split("(")[0].upper()


def clause_score(doc, requests):
    text = doc.page_content.lower()
    score = 0
    for path in requests.get(authority_key(doc.metadata), []):
        # References such as "sub-section (2)" are weaker than provision headings.
        positions = [re.search(r"(?:^|\s|\[)" + re.escape(part) + r"(?=\s|[.—])", text)
                     for part in path]
        if all(positions) and [m.start() for m in positions] == sorted(m.start() for m in positions):
            score += 1
            if not re.search(r"(?:section|clause|article|rule)\s*$", text[:positions[-1].start()]):
                score += 1
    return score
