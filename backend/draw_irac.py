"""Generate fictional holdouts locally. Never feed model verdicts or prior trials to the generator."""
import argparse
import hashlib
import json
from pathlib import Path
import secrets

import httpx
from pydantic import BaseModel, Field

from benchmark_scenarios import scenario


class Record(BaseModel):
    facts: list[str] = Field(min_length=4, max_length=5)


TOPICS = {
    "permission": ("2019", "a dispute over permission to move a valuable movable item and the timing of a change of plans",
                   "Does the record establish theft at the taking or later dishonest conversion?",
                   ["IPC Section 378", "IPC Section 403"]),
    "detention": ("2019", "a suspected offence punishable by up to five years, police reasons for arrest, cooperation and a magistrate reviewing detention",
                  "What facts support or undermine the necessity of arrest and judicial authorisation of detention?",
                  ["CrPC Section 41"]),
    "assembly": ("2024", "a public order restriction on a peaceful gathering by citizens with evidence both for and against the restriction",
                 "How should the court assess the restriction on peaceful assembly and possible alternatives?",
                 ["Constitution of India Article 19"]),
    "identity": ("2019", "a criminal accusation where the identity of a perpetrator is disputed and two pieces of indirect evidence point in competing directions",
                 "Is the chain of circumstantial evidence complete enough to exclude innocent explanations?",
                 ["IEA Section 101", "IEA Section 106"]),
}


def draw():
    cases = {}
    for name, (year, subject, question, laws) in TOPICS.items():
        prompt = (f"Invent a new fictional Indian case in {year} about {subject}. Write four or five "
                  "simple factual sentences in chronological order, one per list entry. State concrete events, "
                  "including a detail that each side can use. No legal opinions, outcomes, citations, headings, "
                  "quotes or real names. Avoid cameras, badges, violins, bicycles, workshops and marches.")
        response = httpx.post("http://127.0.0.1:11434/api/generate", trust_env=False, timeout=180,
                              json=dict(model="llama3:latest", prompt=prompt, stream=False,
                                        format=Record.model_json_schema(),
                                        options=dict(seed=secrets.randbelow(2**30), temperature=.85)))
        record = Record.model_validate_json(response.raise_for_status().json()["response"])
        facts = " ".join(f.strip().rstrip(".") + "." for f in record.facts)
        cases[name] = scenario(f"Fictional {name} dispute ({year})", facts, question, *laws)
    return cases


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    path = parser.parse_args().manifest
    data = json.dumps(draw(), indent=2).encode()
    with path.open("xb") as out:
        out.write(data)
    print(hashlib.sha256(data).hexdigest(), flush=True)
