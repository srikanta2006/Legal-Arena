"""Repeatable API benchmark. Start the backend with Ollama before running."""
import argparse
import json
import httpx

CASES = {
    "lalita": {
        "title": "L. v. Government of UP (2013)",
        "facts": "A parent reported the alleged kidnapping of a child in writing. Police initially took no action. A first information report was registered after the parent approached the superintendent. The Supreme Court considered police duties at the point of receiving information. For this simulation, assume the written report disclosed a cognizable offence. Its truth had not yet been tested.",
        "legal_question": "If the information already discloses a cognizable offence, can police first test its truth through a preliminary inquiry before registering the FIR?",
        "jurisdiction": "India",
        "applicable_laws": [
            "CrPC Section 154"
        ]
    },
    "contested": {
        "title": "Disputed first report (fictional, 2013)",
        "facts": "The parent says the first written report described a named adult forcibly taking the child. The station officer says the first report only described an overdue return from school. The parties agree that police began a preliminary inquiry and registered an FIR after a later written allegation of kidnapping. The original report is missing and there is no independent evidence of its contents.",
        "legal_question": "On this disputed record, was immediate FIR registration mandatory because the first information disclosed a cognizable offence, or could police conduct a preliminary inquiry to ascertain disclosure?",
        "jurisdiction": "India",
        "applicable_laws": [
            "CrPC Section 154"
        ]
    }
}


def run(name, port):
    url = f"http://127.0.0.1:{port}/api/"
    with httpx.Client(base_url=url, timeout=600, trust_env=False) as client:
        case_id = client.post("cases", json=CASES[name]).raise_for_status().json()["case_id"]
        print(name, case_id, flush=True)
        rounds = []
        citations = 0
        verdict = None
        completed = False
        with client.stream("GET", f"debate/stream/{case_id}?max_rounds=3") as stream:
            stream.raise_for_status()
            for line in stream.iter_lines():
                if not line.startswith("data: "):
                    continue
                event = json.loads(line[6:])
                if event["event"] == "error":
                    raise RuntimeError(event["message"])
                data = event.get("data", {})
                for side in ("prosecution", "defence"):
                    if side + "_argument" in data:
                        keys = [s["metadata"]["chunk_id"] for s in data[side + "_sources"]]
                        citations += bool(keys)
                        print(side, keys, json.dumps(data[side + "_argument"]), flush=True)
                if "judge_scores" in data:
                    rounds.append(data["judge_scores"])
                    print(json.dumps(data["issue_record"]), rounds[-1], flush=True)
                if "final_verdict_details" in data:
                    verdict = data["final_verdict_details"]
                if event["event"] == "debate_completed":
                    completed = True
        if not completed or len(rounds) != 3 or not verdict or len(verdict["round_impacts"]) != 3:
            raise RuntimeError("Incomplete trial")
        totals = {side: sum(sum(r[side].values()) for r in rounds) for side in rounds[0]}
        print(json.dumps(dict(totals=totals, cited_submissions=citations, verdict=verdict["verdict"],
                              decisive_round=verdict["decisive_round"], reasons=verdict["legal_reasoning"],
                              authorities=verdict["key_authorities"])), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8011)
    parser.add_argument("--case", choices=CASES)
    args = parser.parse_args()
    for name in ([args.case] if args.case else CASES):
        run(name, args.port)
