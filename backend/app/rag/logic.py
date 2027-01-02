"""Conservative checks for explicit changes to a cited condition."""
import re


def changes_rule(claim: str, rules: list[str]) -> bool:
    if not rules:
        return False
    text = " ".join(claim.lower().split())
    support = " ".join(" ".join(rules).lower().split())
    # Avoid treating a disjunction as a list of cumulative requirements.
    if re.search(r"\bor\b", support) and not re.search(r"\b(?:unless|provided that|only if)\b", support):
        if re.search(r"\b(?:alone|by itself)\b.*\b(?:cannot|insufficient|not enough|inadequate)\b.*\bunless\b.*\balso\b", text):
            return True
    # Opposite outcomes under the same conditional assignment.
    def polarity(sentence):
        outcomes = re.findall(
            r"\b(?:who|that|which) (?:would |will )?(fail|lose|win|succeed|prevail)s? "
            r"(?:if|when|in the absence of|without)\b", sentence)
        return {word in {"win", "succeed", "prevail"} for word in outcomes}

    source, target = polarity(support), polarity(text)
    return bool(source and target and source.isdisjoint(target))
