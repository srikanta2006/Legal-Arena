"""Resolve only explicit statute names. Never infer applicability from dates."""
import re

NAMES = {
    "COI": "constitution of india",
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
NUMBER = r"(\d{1,3}[a-z]?)\b"


def references(text):
    codes, sections = set(), set()
    for code, pattern in PATTERNS.items():
        for match in pattern.finditer(text):
            codes.add(code)
            after = re.match(r"[\s.:,-]*(?:s(?:ec(?:tion)?)?\.?\s*|article\s*|§\s*)?" + NUMBER,
                             text[match.end():], re.I)
            before = re.search(r"(?:\bs(?:ec(?:tion)?)?\.?\s*|article\s*|§\s*)" + NUMBER +
                               r"\s+(?:of\s+(?:the\s+)?)?$", text[:match.start()], re.I)
            if after or before:
                sections.add((code, (after or before)[1].upper()))
    return codes, sections


def scope(query, laws, filters):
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
    return where, {pair for pair in pins | refs if pair[0] in codes}
