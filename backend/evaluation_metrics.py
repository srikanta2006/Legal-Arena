"""Offline, case-weighted evaluation. Only primary trials contribute to merits."""
from collections import Counter
from statistics import mean
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.rag.temporal import eligible

SIDES = ("prosecution", "defence")
DECISIVE = {"yes", "no"}


class Form(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Rubric(Form):
    issue: int = Field(ge=0, le=2)
    rule_support: int = Field(ge=0, le=2)
    application: int = Field(ge=0, le=2)
    engagement: int = Field(ge=0, le=2)
    conclusion: int = Field(ge=0, le=2)


class Pair(Form):
    slot: int = Field(ge=1)
    claim: str = Field(min_length=1)
    support: Literal["supported", "misapplied", "uncertain"]
    excerpt: str
    version: Literal["applicable", "wrong", "unknown"]


class CitationReview(Form):
    pairs: list[Pair]
    uncited: list[str]


class ArgumentReview(CitationReview):
    rubric: Rubric


class Finding(Form):
    answer: Literal["yes", "no", "ambiguous"]


class Merits(CitationReview):
    points: list[bool]
    critical_error: bool
    contradictory_order: bool


def ratio(n, d):
    return n / d if d else None


def average(values):
    values = [v for v in values if v is not None]
    return mean(values) if values else None


def retrieval(chunk_ids, catalog, relevant, targets):
    ranked = list(dict.fromkeys(catalog[k].metadata["document_id"] if k in catalog
                                else k.rsplit(":chunk:", 1)[0] for k in chunk_ids))
    top = ranked[:5]
    valid = {catalog[k].metadata["document_id"] for k in chunk_ids if k in catalog}
    hits = len(set(top) & valid & relevant)
    return dict(precision_at_5=hits / 5 if relevant else None,
                recall_at_5=ratio(hits, len(relevant)), top5=top,
                target_at_5=bool(set(top) & valid & targets),
                target_exposed=bool(valid & targets))


def citation_counts(text, slots, review, as_of):
    """Each slot is None (unknown identity), [] (unretrieved), or cited passages."""
    counts = Counter(slots=len(slots))
    if review is None:
        for docs in slots:
            counts["fabricated" if docs is None else "unretrieved" if not docs else "pending"] += 1
        counts["unreviewed_texts"] += 1
        return counts
    if {x.slot for x in review.pairs} != set(range(1, len(slots) + 1)):
        raise ValueError("Every citation needs claim attribution")
    if any(not c.strip() or c not in text for c in review.uncited):
        raise ValueError("Invalid uncited claim")
    counts["uncited"] += len(set(review.uncited))
    seen = set()
    for pair in review.pairs:
        key = (pair.slot, pair.claim.strip())
        if not key[1] or key[1] not in text or key in seen:
            raise ValueError("Invalid or duplicate claim")
        seen.add(key)
        docs = slots[pair.slot - 1]
        if docs is None:
            status = "fabricated"
        elif not docs:
            status = "unretrieved"
        elif pair.version == "wrong" or not all(eligible(d.metadata, as_of) for d in docs):
            status = "wrong_version"
        elif pair.support == "misapplied":
            status = "misapplied"
        elif pair.support == "uncertain" or pair.version == "unknown":
            status = "uncertain"
        elif not pair.excerpt.strip() or not any(pair.excerpt in d.page_content for d in docs):
            raise ValueError("Support must quote the cited passage")
        else:
            status = "supported"
        counts[status] += 1
    counts["pairs"] += len(seen)
    return counts


def citation_summary(counts):
    return dict(counts=dict(counts), correctness=(
        None if counts["unreviewed_texts"] or counts["uncertain"]
        else ratio(counts["supported"], counts["pairs"])))


def outcome(answer, expected, merits, point_count):
    if merits is not None and len(merits.points) != point_count:
        raise ValueError("Review must cover each reference point")
    correct = None if answer == "pending_review" else answer == expected
    agreement = False if correct is False else None
    if correct and merits is not None:
        agreement = all(merits.points) and not merits.critical_error and not merits.contradictory_order
    return correct, agreement


def stability(answers):
    repeated = [answers.get(f"r{i}") for i in (1, 2, 3)]
    swap = answers.get("swap")
    # All answers use proposition polarity. Reversing advocates does not negate the question.
    stable = len(set(repeated)) == 1 if all(a in DECISIVE for a in repeated) else None
    flip = repeated[0] != swap if repeated[0] in DECISIVE and swap in DECISIVE else None
    return stable, flip


def aggregate(cases, repeats, swap):
    n = len(cases)
    if not n:
        raise ValueError("Empty split")
    def accuracy(key):
        positive = sum(c[key] is True for c in cases)
        pending = sum(c[key] is None for c in cases)
        return dict(correct=positive, assigned=n, pending_review=pending,
                    rate=None if pending else positive / n)

    decisive = [c for c in cases if c["answers"]["r1"] in DECISIVE]
    accuracy_result = accuracy("correct")
    accuracy_result.update(decisive=len(decisive), decisive_accuracy=average(c["correct"] for c in decisive),
                           completion_rate=sum(c["status"] in {"completed", "abstained"}
                                               for c in cases) / n,
                           dispositions=dict(Counter(c["answers"]["r1"] for c in cases)))
    counts = Counter()
    for c in cases:
        counts.update(c["citations"]["counts"])
    complete = sum(c["consistent"] is not None for c in cases)
    stable = sum(c["consistent"] is True for c in cases)
    paired = [c for c in cases if c["flip"] is not None]
    flips = sum(c["flip"] for c in paired)
    quality = [c["quality"] for c in cases if c["quality"] is not None]
    pending = any("pending_review" in [c["answers"].get(f"r{i}") for i in range(1, 4)]
                  for c in cases)
    return dict(
        verdict_accuracy=accuracy_result,
        substantive_agreement=accuracy("agreement"),
        argument_quality=dict(mean_out_of_10=average(quality), scored_cases=len(quality),
                              unscored_submissions=sum(c["unscored"] for c in cases)),
        retrieval_relevance=dict(
            precision_at_5=average(c["precision_at_5"] for c in cases),
            recall_at_5=average(c["recall_at_5"] for c in cases),
            scored_cases=sum(c["recall_at_5"] is not None for c in cases),
            target_exposed_cases=sum(c["target_exposed"] for c in cases)),
        citation_correctness=citation_summary(counts),
        judge_consistency=dict(stable=stable, decisive_triples=complete, unstable=complete-stable,
                               incomplete=n-complete if repeats == 3 else 0, assigned=n if repeats == 3 else 0,
                               rate=stable/n if repeats == 3 and not pending else None),
        adversarial_fairness=dict(
            assigned=n if swap else 0, decisive_pairs=len(paired), flips=flips,
            incomplete=n-len(paired) if swap else 0,
            flip_rate=ratio(flips, len(paired)), agreement=ratio(len(paired)-flips, len(paired)),
            both_favor_prosecution=sum(c["flip"] and c["answers"]["swap"] == "no" for c in paired),
            both_favor_defence=sum(c["flip"] and c["answers"]["swap"] == "yes" for c in paired)))
