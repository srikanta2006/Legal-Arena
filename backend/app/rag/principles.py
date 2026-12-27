"""Source-indexed issue summaries, never outcomes. Bind every anchor to a retrieved chunk."""
import re
from dataclasses import dataclass
from app.rag.legislation import references


@dataclass(frozen=True)
class Principle:
    issue: str
    rule: str
    sources: tuple[str, ...]


# Subject tags narrow noisy retrieval. A question can open multiple issues.
TOPICS = {
    "registration": r"\bfir\b|first information|preliminary inquiry",
    "arrest": r"(?<!pre-)(?<!pre )\barrest\b|\bdetention\b|\bremand\b",
    "proof": r"circumstantial|chain of evidence|burden of proof|unexplained",
    "defence": r"private defen[cs]e|self.defen[cs]e",
    "confession": r"confess|discovery|custodial statement",
    "property": r"theft|misappropriat|dishonest conversion|stolen property",
    "bail": r"anticipatory bail|pre.arrest bail",
    "expression": r"freedom.{0,30}speech|peaceful assembly|public assembly|speech and|right to assemble",
}
RELATED = {"defence": ["BNS Section 40"], "property": ["IPC Section 403"]}


def topics(question):
    return {key for key, pattern in TOPICS.items() if re.search(pattern, question, re.I)}


def expanded_laws(state):
    laws = list(state.get("applicable_laws", []))
    codes, _ = references(" ".join(laws + [state["legal_question"]]))
    for topic in sorted(topics(state["legal_question"])):
        for law in RELATED.get(topic, []):
            if law.split()[0] in codes and law not in laws:
                laws.append(law)
    return laws


def bind(state, allowed):
    question = state["legal_question"]
    active = topics(question)
    codes, _ = references(" ".join([question, *state.get("applicable_laws", [])]))
    result = []

    def add(topic, title, text, *links):
        if topic not in active:
            return
        keys = []
        for document, anchor in links:
            key = next((k for k, source in allowed.items()
                        if source.document_id == document and anchor in source.relevant_text), None)
            if not key:
                return
            keys.append(key)
        result.append(Principle(title, text, tuple(dict.fromkeys(keys))))

    if "CRPC" in codes:
        add("registration", "disclosure", "Information disclosing a cognizable offence requires registration without a preliminary inquiry.",
            ("sc-lalita", "no preliminary inquiry is permissible"))
        add("registration", "limited inquiry", "If disclosure is absent but inquiry appears necessary, its only purpose is to determine whether a cognizable offence is disclosed.",
            ("sc-lalita", "indicates the necessity for an inquiry"))
        add("registration", "truth testing", "The preliminary inquiry concerns disclosure, not the truth of the information.",
            ("sc-lalita", "not to verify the veracity"))
        add("registration", "recordkeeping", "The station diary must reflect information relating to cognizable offences and any decision to conduct a preliminary inquiry.",
            ("sc-lalita", "the decision to conduct a preliminary inquiry"))
        add("registration", "non-registration", "The directions call for action against officers who fail to register despite disclosure of a cognizable offence.",
            ("sc-lalita", "Action must be taken against erring officers"))
        scope = ("sc-arnesh", "may extend to seven years")
        add("arrest", "necessity", "For offences within the seven year ceiling, arrest should not be automatic. The officer must assess necessity.",
            ("sc-arnesh", "not to automatically arrest"), scope)
        add("arrest", "reasons", "For offences within the seven year ceiling, the officer seeking further detention must provide the checklist, reasons and material supporting arrest.",
            ("sc-arnesh", "furnish the reasons and materials"), scope)
        add("arrest", "judicial scrutiny", "Within the seven year ceiling the magistrate must examine the police report and record satisfaction before authorising detention.",
            ("sc-arnesh", "only after recording its satisfaction"), scope)
        add("bail", "eligibility", "A person anticipating arrest for a non-bailable offence may seek a direction from the High Court or Court of Session.",
            ("in-crpc-s438", "apprehending arrest"))
        add("bail", "risk factors", "The court may weigh gravity, antecedents and risk of flight when considering anticipatory bail.",
            ("in-crpc-s438", "possibility of the applicant to flee"))
        add("bail", "cooperation", "An anticipatory bail direction may require availability for police questioning.",
            ("in-crpc-s438", "available for interrogation"))
        add("bail", "witness protection", "Conditions may prohibit threats, inducements or promises intended to deter disclosure by a person familiar with the facts.",
            ("in-crpc-s438", "it may include such conditions"), ("in-crpc-s438", "dissuade him from disclosing"))
    if "IEA" in codes:
        add("proof", "burden", "A party seeking judgment on facts it asserts bears the burden of proving them.",
            ("in-iea-s101", "must prove that those facts exist"))
        add("proof", "complete chain", "Circumstantial evidence must form a complete chain excluding reasonable grounds consistent with innocence.",
            ("sc-chain", "chain of evidence so complete"))
        add("proof", "alternatives", "Circumstances supporting conviction must be fully established and exclude alternative explanations consistent with innocence.",
            ("sc-chain", "should exclude every possible hypothesis"))
        add("proof", "special knowledge", "A person bears the burden of proving a fact especially within that person's knowledge.",
            ("in-iea-s106", "especially within the knowledge"))
        add("confession", "police confession", "A confession made to a police officer cannot be proved against an accused as a whole.",
            ("in-iea-s25", "No confession made to a police-officer"))
        add("confession", "custody", "A custodial confession is barred against its maker unless made in the immediate presence of a magistrate, subject to the limited discovery rule.",
            ("in-iea-s26", "immediate presence"), ("in-iea-s27", "relates distinctly"))
        add("confession", "discovery", "When discovery from information supplied by an accused in police custody is proved, only the information distinctly related to the discovered fact may be proved under that exception.",
            ("in-iea-s27", "relates distinctly"))
    if "BNS" in codes:
        add("defence", "necessity", "Private defence permits no more harm than is necessary for protection.",
            ("in-2023-45-s37", "more harm than it is necessary"))
        add("defence", "duration", "Defence of the body lasts only while a reasonable apprehension of bodily danger continues.",
            ("in-2023-45-s40", "as long as such apprehension"))
        add("defence", "onset", "Reasonable apprehension arising from an attempt or threat can trigger bodily defence before the offence is committed.",
            ("in-2023-45-s40", "attempt or threat"))
    if "IPC" in codes:
        add("property", "taking", "Theft requires moving movable property out of another person's possession without consent and with dishonest intent at that taking.",
            ("in-ipc-s378", "intending to take dishonestly"))
        add("property", "conversion", "Dishonestly misappropriating movable property or converting it to one's own use is separately punishable.",
            ("in-ipc-s403", "dishonestly misappropriates or converts"))
        add("property", "timing", "Theft turns on intent and consent at the taking. A later dishonest conversion requires separate assessment as misappropriation.",
            ("in-ipc-s378", "without that person's consent"), ("in-ipc-s403", "converts to his own use"))
    if "COI" in codes or not codes:
        rights = ("in-coi-a19", "assemble peaceably and without arms")
        add("expression", "protected activity", "Citizens have rights to speech and expression and to assemble peaceably without arms.", rights)
        add("expression", "speech restrictions", "The speech guarantee permits reasonable legal restrictions in the interests of public order.",
            rights, ("in-coi-a19", "public order, decency"))
        add("expression", "assembly restrictions", "Public order can justify reasonable restrictions imposed by law on peaceful assembly.",
            rights, ("in-coi-a19", "public order, reasonable restrictions"))
    # Keep an expressly disputed exception attached to the general premise.
    discovery = next((p for p in result if p.issue == "discovery"), None)
    if discovery and "discovery" in question.lower():
        result = [Principle(p.issue, p.rule + " " + discovery.rule,
                            tuple(dict.fromkeys(p.sources + discovery.sources)))
                  if p.issue in {"police confession", "custody"} else p for p in result]
    return result
