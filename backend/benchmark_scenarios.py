"""Three-round API benchmark using public, fictional educational records only."""
import argparse
import json
import re
from pathlib import Path

import httpx

from evaluate_debate import CASES


def scenario(title, facts, question, *laws):
    return dict(title=title, facts=facts, legal_question=question,
                jurisdiction="India", applicable_laws=list(laws))


SCENARIOS = {
    "fir": CASES["lalita"],
    "arrest": scenario("Arrest without reasons (fictional, 2019)",
        "A trader was accused of cheating punishable by up to seven years. The trader appeared voluntarily and provided records. Police arrested the trader without a warrant or recorded reasons for necessity. The magistrate received only a copy of the complaint.",
        "Was arrest automatic on this accusation, and what should the officer and magistrate have examined before detention?",
        "CrPC Section 41", "IPC Section 420"),
    "circumstantial": scenario("The shared workshop (fictional, 2019)",
        "A workshop owner was found dead after closing. The accused was seen entering earlier that evening. Three other employees had keys. No witness saw the attack and no weapon was recovered. The accused gave no explanation for the visit.",
        "Can an unexplained visit alone complete the chain of circumstantial evidence and discharge the prosecution burden of proof?",
        "IEA Section 101", "IEA Section 102", "IEA Section 106"),
    "private_defence": scenario("The retreating assailant (fictional, 2025)",
        "An attacker raised a stick. The shopkeeper disarmed the attacker. The parties agree that the attacker then turned and ran away. The shopkeeper chased and struck the attacker again causing a fracture. No continuing threat is alleged.",
        "Could the right of private defence justify the later blow after the danger ended, and was that harm necessary?",
        "BNS Section 34", "BNS Section 35", "BNS Section 37", "BNS Section 38"),
    "confession": scenario("The recovered watch (fictional, 2019)",
        "During police custody a suspect confessed to stealing a watch and identified a hiding place. No magistrate was present. Officers discovered the watch there for the first time. There was no independent eyewitness.",
        "May the entire confession to the police be proved against the accused, or only information distinctly related to the discovery?",
        "IEA Section 25", "IEA Section 26", "IEA Section 27"),
    "theft": scenario("The borrowed camera (fictional, 2019)",
        "The owner voluntarily lent a camera for a weekend. Assume the borrower intended to return it when taking possession. Days later the borrower decided to sell it and kept the proceeds.",
        "Does the later dishonest conversion amount to theft at the initial taking, or dishonest misappropriation of movable property?",
        "IPC Section 378", "IPC Section 403"),
    "bail": scenario("Threats before arrest (fictional, 2019)",
        "An applicant fears arrest for a non-bailable offence. The applicant has no previous convictions and offers to cooperate. The complainant produced messages asking a witness to withdraw. Authorship has not been established.",
        "How should the court consider anticipatory bail and conditions addressing witness influence and cooperation?",
        "CrPC Section 438"),
    "constitutional": scenario("The silent march (fictional)",
        "Students organised a peaceful unarmed march. The district authority prohibited every public assembly across the city for a month. Officials cited public order but provided no specific threat assessment. Organisers offered a shorter route.",
        "How should the constitutional freedoms of speech and peaceful assembly be weighed against the public order restriction and narrower alternatives?",
        "Constitution of India Article 19"),
}


def run(client, name, directory):
    case = SCENARIOS[name]
    cid = client.post("cases", json=case).raise_for_status().json()["case_id"]
    path = directory / (name + ".jsonl")
    print(name, cid, flush=True)
    with path.open("x", encoding="utf8") as out:
        with client.stream("GET", f"debate/stream/{cid}?max_rounds=3") as stream:
            stream.raise_for_status()
            for line in stream.iter_lines():
                if not line.startswith("data: "):
                    continue
                event = json.loads(line[6:])
                print(json.dumps(event, ensure_ascii=False), file=out, flush=True)
                data = event.get("data", {})
                for side in ("prosecution", "defence"):
                    if side + "_argument" in data:
                        print(side, [s["metadata"]["chunk_id"] for s in data[side + "_sources"]], flush=True)
                if "judge_scores" in data:
                    print("scores", [sum(x.values()) for x in data["judge_scores"].values()], flush=True)
                if "final_verdict_details" in data:
                    print("verdict", data["final_verdict_details"]["verdict"], flush=True)
                if event["event"] in ("error", "debate_completed"):
                    print(name, event["event"], event.get("message", ""), flush=True)
                    return
            print(name, "incomplete stream", flush=True)


def normalized(text):
    # Ignore formatting, the agreement lead-in and punctuation, preserving negation.
    words = re.findall(r"\w+", text.casefold())
    return words[3:] if words[:3] == ["i", "agree", "that"] else words


def summarize(path):
    submissions, rounds, repeats = [], [], []
    result = dict(submissions=submissions, rounds=rounds, cross_speaker_reuse=repeats,
                  verdict=None, status="incomplete")
    for line in path.read_text(encoding="utf8").splitlines():
        event = json.loads(line)
        data = event.get("data", {})
        if event["event"] == "case_started":
            result["case_id"] = event["case_id"]
        for side in ("prosecution", "defence"):
            if side + "_argument" not in data:
                continue
            argument = data[side + "_argument"]
            point = argument.split("\n\n", 1)[0]
            label = f"{side} R{len(rounds)+1}"
            for old in submissions:
                if old["side"] != side and normalized(point) == normalized(old["point"]):
                    repeats.append([old["label"], label])
            submissions.append(dict(label=label, side=side, point=point, public_text=argument,
                                    sources=[s["metadata"] for s in data[side+"_sources"]]))
        if "judge_scores" in data:
            rounds.append(dict(scores=data["judge_scores"], issues=data.get("issue_record"),
                               observations=data.get("judge_observations")))
        if "final_verdict_details" in data:
            result["verdict"] = data["final_verdict_details"]
        if event["event"] == "error":
            result.update(status="withheld", error=event["message"])
        if event["event"] == "debate_completed" and result["verdict"] and len(rounds) == 3:
            result["status"] = "completed"
    result["round_totals"] = [{s: sum(m.values()) for s, m in r["scores"].items()} for r in rounds]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8011)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cases", nargs="+", choices=SCENARIOS, default=list(SCENARIOS))
    parser.add_argument("--summarize", action="store_true", help="Read saved public events without running trials")
    args = parser.parse_args()
    if args.summarize:
        print(json.dumps({k: summarize(args.output / (k + ".jsonl")) for k in args.cases}, indent=2))
        raise SystemExit
    args.output.mkdir(parents=True, exist_ok=True)
    with httpx.Client(base_url=f"http://127.0.0.1:{args.port}/api/", timeout=600, trust_env=False) as client:
        for name in args.cases:
            try:
                run(client, name, args.output)
            except (httpx.HTTPError, ValueError) as exc:
                print(name, type(exc).__name__, flush=True)
