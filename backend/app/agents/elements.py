"""Public conditions derived from the source-bound summaries in rag.principles."""
from collections import Counter
import re
from app import observability as obs
from typing import Literal

from langchain_core.exceptions import OutputParserException
from pydantic import BaseModel, ValidationError

from app.agents.progression import fact_roles
from app.models.issues import ElementFinding


# Group only necessary conditions together. Context and discretionary factors
# can inform a decision without becoming independent grounds for rejecting it.
CHECKS = {
    ("IPC", "taking"): ("theft", ("movable property", "movement out of another person's possession",
                                  "absence of consent at the taking", "dishonest intent at the taking")),
    ("IPC", "conversion"): ("misappropriation", ("movable property", "misappropriation or conversion to own use",
                                                "dishonesty in that act")),
    ("BNS", "duration"): ("private defence", ("reasonable apprehension of bodily danger at the time of force",)),
    ("BNS", "necessity"): ("private defence", ("harm limited to what was necessary for protection",)),
    ("IEA", "police confession"): ("police confession", ("confession made to a police officer",)),
    ("IEA", "discovery"): ("discovery exception", ("information from an accused in police custody",
                                                   "a new discovery resulting from that information",
                                                   "information distinctly related to the discovered fact")),
    ("CHAIN", "complete chain"): ("circumstantial proof", ("complete chain of evidence",
                                                          "exclusion of reasonable innocent explanations")),
    ("CHAIN", "alternatives"): ("circumstantial proof", ("circumstances fully established",
                                                        "exclusion of reasonable innocent explanations")),
    ("LALITA", "disclosure"): ("registration on disclosure", ("information disclosing a cognizable offence",)),
    ("ARNESH", "necessity"): ("arrest safeguards", ("offence within the seven year ceiling",
                                                    "assessment of necessity by the officer")),
    ("ARNESH", "reasons"): ("further detention", ("offence within the seven year ceiling",
                                                  "checklist, reasons and material provided by police")),
    ("ARNESH", "judicial scrutiny"): ("further detention", ("magistrate examined the police report",
                                                            "recorded judicial satisfaction before authorisation")),
    ("COI", "protected activity"): ("peaceful assembly", ("citizenship", "peaceful assembly", "absence of arms")),
    ("COI", "assembly restrictions"): ("assembly restriction", ("restriction imposed by law",
                                                              "public order connection", "reasonableness")),
    ("CRPC", "risk factors"): ("bail considerations", ("gravity", "antecedents", "flight risk")),
}


def checklist(rules, question):
    checks = {}
    for rule in rules:
        for source in rule.sources:
            for (code, issue), (group, conditions) in CHECKS.items():
                prefix = "in-2023-45-" if code == "BNS" else "in-" + code.lower() + "-"
                if issue != rule.issue or not source.startswith((prefix, "sc-" + code.lower() + ":")):
                    continue
                if group == "misappropriation" and not any(
                        term in question.lower() for term in ("conversion", "misappropriat")):
                    continue
                if code == "COI" and "assembl" not in question.lower():
                    continue
                for condition in conditions:
                    checks.setdefault((group, condition), rule)
    return checks


class Selection(BaseModel):
    element: int
    fact: int
    status: Literal["supported", "contradicted", "disputed", "missing"]


class Selections(BaseModel):
    findings: list[Selection]


class PremiseCheck(BaseModel):
    relation: Literal["direct", "background", "inference", "wrong_time", "wrong_actor"]
    excerpt: str


@obs.check("premise")
def verify_premise(ask, model, condition, status, fact):
    """Check a proposed link without the surrounding story or the advocate's conclusion."""
    if status == "supported":
        if condition == "confession made to a police officer" and not re.search(
                r"\b(confess\w*|admitted (?:to |that )?(?:taking|stealing|committing|killing|his guilt|her guilt))\b",
                fact, re.I):
            return False
        if condition in {"a new discovery resulting from that information",
                         "information distinctly related to the discovered fact"}:
            if re.search(r"\b(?:nothing|no evidence|unsuccessful|did not find|didn't find|found no)\b", fact, re.I):
                return False
    try:
        result = ask(model, PremiseCheck,
                     "Evaluate only this one fact. Is there direct evidence for the proposed status "
                     "of this precise condition? Classify a missing step as inference. A reference "
                     "to a different time or actor is insufficient. Copy a short exact excerpt "
                     "from the fact identifying the decisive evidence or leave empty.",
                     dict(condition=condition, status=status, fact=fact))
    except (ValidationError, OutputParserException):
        return False
    excerpt = result.excerpt.strip()
    return result.relation == "direct" and len(excerpt.split()) >= 2 and excerpt in fact


# Locate relevant sentences in a chronological account. A pause does not by
# itself establish that danger ceased. It requires the timing to be checked.
_FORCE = re.compile(r"\b(struck|hit|kicked|fired|punched|shoved|pushed|stabbed|sprayed|deployed|used force|shot|slapped|blow)\b", re.I)
_BREAK = re.compile(r"\b(intervened|intervention|separated|restrained|disarmed|paused|froze|freeze|withdrew|retreated|ran away|stopped attacking)\b", re.I)
_THREAT = re.compile(r"\b(lung\w+|attac\w+|threat\w+|advanced|charged|raised|menac\w+|continuing danger)\b", re.I)


def event_context(facts):
    events = [(i, text) for i, text in enumerate(facts, 1)]
    action = max((i for i, text in events if _FORCE.search(text)), default=0)
    if not action:
        return ()
    changes = [i for i, text in events if i <= action and _BREAK.search(text)]
    threats = [i for i, text in events if i <= action and _THREAT.search(text)]
    return tuple(sorted(set(changes[-2:] + threats[-1:] + [action])))


def time_gap(facts, context):
    if not context:
        return False
    pause = max((i for i in context if _BREAK.search(facts[i-1])), default=0)
    return bool(pause and not any(i > pause and _THREAT.search(facts[i-1]) for i in context))


def assess(model, ask, facts, checks):
    """Two separate readings. No advocate's assertion can supply a missing fact."""
    if not checks:
        return []
    timeline = event_context(facts) if any(group == "private defence" for group, _ in checks) else ()
    payload = dict(facts=dict(enumerate(facts, 1)), event_context=timeline, conditions={
        n: dict(test=group, condition=term, rule=rule.rule)
        for n, ((group, term), rule) in enumerate(checks.items(), 1)})
    instructions = (
        "For each numbered condition return its element number, status and strongest single fact number. "
        "Use supported only if the fact actually establishes the condition for the relevant actor and time. "
        "Use contradicted only for affirmative contrary evidence, disputed for conflicting accounts, "
        "and missing with fact zero for silence, uncertainty or missing links. Do not infer a negative "
        "from silence or equate a request with permission, a plan with action or suspicion with guilt. "
        "No commentary. Evaluate each condition independently. "
    )
    def read(task):
        try:
            rows = ask(model, Selections, instructions + task, payload).findings
        except (ValidationError, OutputParserException):
            return {}
        counts = Counter(x.element for x in rows)
        return {x.element: x for x in rows if counts[x.element] == 1}

    first = read("Match each condition to the record.")
    second = read("Check for counterevidence and exceptions across the entire record before finding support.")
    _, contested = fact_roles(facts)
    results = []
    for n, ((group, term), rule) in enumerate(checks.items(), 1):
        left, right = first.get(n), second.get(n)
        status, fact = "unverified", None
        if left and left == right:
            if left.status == "missing" and left.fact == 0:
                status = "missing"
            elif left.status != "missing" and 1 <= left.fact <= len(facts):
                fact = left.fact
                status = "disputed" if fact in contested else left.status
        context = timeline if group == "private defence" else ()
        limitation = None
        if context and time_gap(facts, context) and status in {"supported", "unverified", "missing"}:
            limitation = ("The record describes an interruption. Earlier danger alone does not establish "
                          "the position when force was used.")
            status, fact = "unverified", None
        elif status in {"supported", "contradicted"}:
            if (context and fact not in context) or not verify_premise(ask, model, term, status, facts[fact-1]):
                status, fact = "unverified", None
                limitation = "The cited fact did not independently verify this condition."
        results.append(ElementFinding(group=group, condition=term, authorities=rule.sources,
                                      fact=fact, status=status, required=group != "bail considerations",
                                      context=context, limitation=limitation))
    return results


def gaps(findings):
    return [f for f in findings if f.required and f.status != "supported"]


def limited_result(findings):
    """A gap in one test cannot establish a different test or the opposite outcome."""
    if not gaps(findings):
        return None
    parts = []
    if any(f.group == "discovery exception" for f in findings):
        parts.append("The discovery exception cannot establish the whole confession. Only information "
                     "distinctly related to a proved discovery can qualify under this exception.")
    for group in dict.fromkeys(f.group for f in findings if f.required):
        items = [f for f in findings if f.group == group]
        missing = gaps(items)
        if missing:
            parts.append(f"The record does not verify every condition for {group}. "
                         + "The outstanding issues concern "
                         + " and ".join(f.condition for f in missing) + ".")
        else:
            parts.append(f"The record supports the reviewed conditions for {group}.")
    parts.extend(dict.fromkeys(f.limitation for f in findings if f.limitation))
    return " ".join(parts)


def describe(findings):
    return " ".join(f"{f.group.capitalize()} — {f.condition} is {f.status}"
                    + (f" (record fact {f.fact})." if f.fact else ".") for f in findings)
