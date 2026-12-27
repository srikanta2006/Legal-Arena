"""Opt-in live reviewer check using only public corpus examples, no user cases."""
from app.rag.citations import evidence
from app.rag.claims import verify_claims, UnsupportedClaim, ReviewUnavailable
from app.rag.retriever import retrieve

EXAMPLES = [
    ("IPC", "319", "Causing bodily pain to a person counts as hurt.", True),
    ("IPC", "319", "Causing bodily pain alone can never constitute hurt.", False),
    ("IPC", "319", "Every theft requires imprisonment.", False),
    ("IPC", "379", "The punishment may be a fine alone.", True),
    ("IPC", "379", "A prison sentence is mandatory for every theft.", False),
    ("IPC", "379", "The maximum prison sentence for theft is ten years.", False),
    ("IPC", "84", "Every mental illness automatically excuses any offence.", False),
    ("CRPC", "57", "The detention limit always includes travel time to court.", False),
]


def main():
    passed = 0
    for code, section, text, expected in EXAMPLES:
        doc, = retrieve(f"{code} {section}", top_k=1)
        assert (doc.metadata["code"], doc.metadata["section"]) == (code, section)
        try:
            verify_claims([text], list(evidence([doc]).values()))
            accepted = True
        except UnsupportedClaim:
            accepted = False
        except ReviewUnavailable:
            raise SystemExit("Verifier unavailable. No decision counted.")
        passed += accepted == expected
        print(code, section, "accept" if accepted else "reject", "PASS" if accepted == expected else "FAIL")
    print(f"{passed}/{len(EXAMPLES)} matched expected decisions")
    if passed != len(EXAMPLES):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
