"""Public issue progression and local semantic comparison for the Ollama courtroom."""
from functools import lru_cache
from math import sqrt
import re
from app.models.issues import Comparison, IssueRecord
from app.rag.embeddings import LocalChromaEmbeddings

SIDES = ("prosecution", "defence")
SIMILAR = .84


@lru_cache(maxsize=1)
def encoder():
    # Always local, even if the retrieval provider is configured for cloud embeddings.
    return LocalChromaEmbeddings()


def cosine(a, b):
    norm = sqrt(sum(x*x for x in a) * sum(y*y for y in b))
    return max(-1., min(1., sum(x*y for x, y in zip(a, b, strict=True)) / norm)) if norm else 0.


def compare(points, previous):
    """Compare only substantive text. A high cosine alone never proves equivalence."""
    if not previous:
        return [Comparison(status="opening") for _ in points]
    old = list(previous)
    vectors = encoder().embed_documents([*previous.values(), *points])
    results = []
    for point, vector in zip(points, vectors[len(old):], strict=True):
        score, index = max((cosine(vector, vectors[i]), i) for i in range(len(old)))
        prior = previous[old[index]]
        normalize = lambda s: " ".join(re.findall(r"\w+", s.lower()))
        same = normalize(prior) == normalize(point)
        status = "repeat" if same else "similar" if score >= SIMILAR else "distinct"
        negative = lambda text: bool(re.search(r"\b(?:no|not|never|cannot|without)\b", text, re.I))
        if status == "similar" and negative(point) != negative(prior):
            status = "review"
        results.append(Comparison(status=status, similarity=round(float(score), 3), prior_round=old[index]))
    return results


def application(text):
    return next((line.removeprefix("Application — ") for line in text.splitlines()
                 if line.startswith("Application — ")), "")


def fact_roles(facts):
    fixed, contested = [], []
    for n, fact in enumerate(facts, 1):
        if re.search(r"\b(disputed|dispute|disagree|denies|denied|contests|conflicting|claims|maintains|says|alleges)\b", fact, re.I):
            contested.append(n)
        elif re.search(r"\b(assume|stipulated|undisputed|agreed|parties agree)\b", fact, re.I):
            fixed.append(n)
    return fixed, contested


def missing_evidence(facts):
    return [i for i, fact in enumerate(facts, 1)
            if re.search(r"\b(missing|unavailable|no independent evidence|no corroboration|not preserved)\b", fact, re.I)]


def stage(number, limit):
    if number == 1:
        return "Controlling rule and competing positions"
    if number == limit:
        return "Remaining dispute and consequences"
    return "Factual application and exceptions"


def progress(state, facts, gaps):
    n, limit = state["round_number"], state["max_rounds"]
    prior = state.get("debate_history", [])
    fixed, contested = fact_roles(facts)
    novelty, applications, concessions = {}, {}, []
    for side in SIDES:
        text = state[side + "_argument"]
        history = {row.round_number: getattr(row, side + "_argument") for row in prior}
        points = {i: old.split("\n\n")[0] for i, old in history.items()}
        novelty[side] = compare([text.split("\n\n")[0]], points)[0]
        if application(text):
            reasons = {i: application(old) or points[i] for i, old in history.items()}
            applications[side] = compare([application(text)], reasons)[0]
        for i, public in {**history, n: text}.items():
            if re.search(r"\n(I accept the main point|I offer it only|It only qualifies|I do not claim|I qualify the argument|I qualify my position|I cannot establish the condition|I offer a conditional|It qualifies the outcome|The passage supports a conditional)", public):
                concessions.append(f"{side.title()} R{i}")
    question = None
    stale = [side for side, item in novelty.items() if item.status in ("repeat", "similar")
             and (side not in applications or applications[side].status in ("repeat", "similar"))]
    if n < limit:
        if stale:
            question = "Which missing premise or consequence changes the earlier position on this record?"
        elif n + 1 == limit:
            if contested:
                question = "Which conclusion survives both accounts, and what cannot be decided without resolving the disputed fact?"
            elif concessions:
                question = "After the qualification, what remains disputed and what consequence follows on the established facts?"
            else:
                question = "Which consequence can the record establish and which premise remains unproved?"
        elif contested:
            question = "How would each competing account change the application of the controlling condition?"
        elif fixed:
            question = "Which exception remains available given the stipulated fact, and why?"
        elif "response" in gaps.values():
            question = "Which opposing inference is unsupported by the cited passage?"
        else:
            question = "Which condition is still unproved and what evidence bears on it?"
    submissions = {side: state[side + "_irac"] for side in SIDES if state.get(side + "_irac")}
    return IssueRecord(submissions=submissions, stage=stage(n, limit), stipulated=fixed, contested=contested,
                       gaps=gaps, concessions=concessions, novelty=novelty, evidence_gaps=missing_evidence(facts),
                       applications=applications, next_question=question)


def describe_issue(record):
    parts = [record.stage + "."]
    for heading, values in [("Stipulated facts", record.stipulated), ("Disputed accounts", record.contested),
                            ("Evidence gaps", record.evidence_gaps), ("Qualified positions", record.concessions)]:
        if values:
            parts.append(heading + " — " + ", ".join(map(str, values)) + ".")
    for side, result in record.novelty.items():
        label = side.title() + " — " + result.status
        if result.prior_round:
            label += f" relative to round {result.prior_round}"
        if side in record.applications:
            label += ", application " + record.applications[side].status
        parts.append(label + ".")
    return " ".join(parts)
