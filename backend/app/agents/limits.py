"""Evidence constraints shared by advocates and the bench. No case or winner IDs."""
import re

from app.rag.hybrid import tokens


def record_limits(facts):
    """Find express limits. Absence of a document is not proof of what the writer thought."""
    result = {}
    for index, fact in enumerate(facts, 1):
        text = fact.casefold()
        if re.search(
                r"\b(?:authorship|sender|author|attribution|identity of the sender)\s+"
                r"(?:(?:is|was|remains|has|been|still|yet)\s+)+"
                r"(?:unknown|unverified|unproved|disputed|unclear|unidentified)\b"
                r"|\b(?:authorship|sender|author|attribution|identity of the sender)\s+"
                r"(?:(?:is|was|has|had|could)\s+)?not (?:yet )?(?:be |been )?(?:identified|established|verified|proved)\b"
                r"|\b(?:unknown|unverified|disputed|unidentified) (?:sender|author|authorship)\b", text):
            result["attribution"] = index
        if re.search(r"\b(?:no|without|missing|absent|failed to record)\s+"
                     r"(?:a warrant or )?(?:(?:any|written|recorded|recording|specific|stated|the)\s+)*reasons?\b"
                     r"|\breasons? (?:were |are )?(?:missing|absent|not recorded)\b", text):
            result["reasons"] = index
        if re.search(r"\b(?:no|without|missing|absent|lack of) (?:a |any )?(?:specific )?(?:threat|risk) assessment\b", text):
            result["assessment"] = index
        if re.search(r"\b(?:no (?:ongoing|continuing|further) (?:danger|threat)|(?:danger|threat) (?:had |has )?(?:ceased|ended))\b", text):
            result["danger_ended"] = index
        if re.search(r"\b(?:voluntarily (?:lent|loaned|handed over)|with (?:the )?(?:owner.s )?consent)\b", text):
            result["consent"] = index
        if re.search(r"\b(?:intended|planned) to return\b.{0,60}\b(?:at first|at the outset|when taking|initially|when borrowing)\b", text):
            result["intent"] = index
        if re.search(r"\b(?:parties agree|undisputed|stipulated|agreed)\b.{0,80}\b(?:ran away|fled|retreated|withdrew)\b", text):
            result["withdrawal"] = index
    return result


def unsupported_inference(text, facts):
    statement = text.lower()
    limits = record_limits(facts)
    if re.search(
            r"\bdoubts? (?:as to|about|regarding|over|on) (?:\w+ ){0,4}innocence\b"
            r"|\b(?:accused|defendant|defence) (?:must|has to|needs to|is required to) "
            r"(?:prove|establish|demonstrate) (?:\w+ ){0,3}innocence\b", statement):
        return True
    if "consent" in limits and re.search(r"\b(?:without (?:the )?(?:owner.s )?consent|did not consent)\b", statement):
        return True
    if "intent" in limits or "consent" in limits:
        if re.search(r"\b(?:amounts? to|constitutes?|establishes|proves|is|was|committed) (?:a |the )?theft\b"
                     r"|\btheft (?:was committed|occurred|is established)\b", statement):
            return True
    if "danger_ended" in limits and re.search(
            r"\b(?:threat|danger) (?:had |has |was |is )?(?:not (?:yet )?(?:ceased|ended|over)|continu\w+|ongoing|persist\w+|remain\w+)"
            r"|\b(?:later|subsequent|second|further) (?:blow|strike|attack|harm|force) "
            r"(?:(?:was|is|could|may|have|been|be|still|potentially) )+(?:justified|necessary|permissible)", statement):
        return True
    if "attribution" in limits and re.search(
            r"\b(?:flight|credibility|influenc\w*|threat\w*|interfer\w*|witness\w*|messag\w*|sent|author\w*)\b", statement):
        return True
    if "reasons" in limits and re.search(
            r"\b(?:automatic(?:ally)?|failed to (?:assess|consider|examine)|did not (?:assess|consider|examine))\b", statement):
        return True
    if "assessment" in limits and re.search(
            r"\b(?:without compromising|no risk|no threat|would have been safe|guaranteed)\b", statement):
        return True
    return False


def bounded_finding(facts, rules):
    """Restrict the finding when missing proof would otherwise be supplied by the model."""
    limits = record_limits(facts)
    by_issue = {p.issue: p for p in rules}
    if ({"withdrawal", "danger_ended"} <= limits.keys()
            and {"duration", "necessity"} <= by_issue.keys()
            and not any(re.search(r"\b(?:renewed|returned|resumed|reappeared|disputed|denies)\b", f, re.I) for f in facts)):
        return ("After the agreed withdrawal, the record shows no continuing danger to justify further force in private defence.",
                f"Record fact {limits['withdrawal']} establishes withdrawal. "
                + by_issue["duration"].rule + " " + by_issue["necessity"].rule,
                limits["danger_ended"])
    if {"intent", "consent"} <= limits.keys() and {"taking", "conversion"} <= by_issue.keys():
        return ("The consensual taking with intent to return does not establish theft. "
                "Any later dishonest conversion must be assessed separately as misappropriation.",
                f"Record fact {limits['consent']} supplies consent at the transfer. "
                + by_issue["taking"].rule + " " + by_issue["conversion"].rule,
                limits["intent"])
    if "attribution" in limits and "risk factors" in by_issue:
        parts = ["Authorship is unproved. Do not attribute the communication to either party or infer flight risk from it.",
                 by_issue["risk factors"].rule]
        for issue in ("cooperation", "witness protection"):
            if issue in by_issue:
                parts.append(by_issue[issue].rule)
        return ("Assess bail without treating the disputed communication as established misconduct.",
                " ".join(parts), limits["attribution"])
    if "reasons" in limits and {"judicial scrutiny", "reasons"} <= by_issue.keys():
        return ("The accusation alone does not justify arrest. The record lacks the reasons needed to demonstrate necessity.",
                "The absence of recorded reasons leaves the officer's actual assessment unknown. "
                + by_issue["reasons"].rule + " " + by_issue["judicial scrutiny"].rule,
                limits["reasons"])
    return None


def relevant_fact(facts, rule, used):
    """Prefer unused facts with a substantive connection to the issue."""
    terms = set(tokens(rule))
    return max(range(len(facts)), key=lambda i: (
        len(set(tokens(facts[i])) & terms) + (1 if facts[i] not in used else 0),
        facts[i] not in used))
