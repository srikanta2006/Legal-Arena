"""Use only public exercises. Live model usage requires an explicit flag."""
import argparse
import json
import time
from urllib.parse import urlsplit

import httpx


def smoke(client, live, contested=False):
    start = time.monotonic()
    for route in ("live", "ready"):
        client.get("/health/" + route).raise_for_status()
    case = dict(title="Lalita Kumari classroom exercise",
                facts="In 2013 a parent reported the kidnapping of a minor. The information disclosed a cognizable offence. Police postponed registration to check the truth of the allegation.",
                legal_question="Could police defer FIR registration for that inquiry?",
                jurisdiction="India", applicable_laws=["CrPC Section 154"])
    if contested:
        case.update(title="Borrowed watch classroom exercise",
                    facts="In 2019 a signed loan note permitted use of a watch. The lender alleges permission was revoked before collection. The borrower denies receiving the revocation. There is no delivery receipt.",
                    legal_question="Has theft at the time of taking been established?",
                    applicable_laws=["IPC Section 378"])
    result = client.post("/api/cases", json=case)
    result.raise_for_status()
    ident = result.json()["case_id"]
    headers = {"X-Case-Token": result.headers["X-Case-Token"]}
    path = "/api/cases/" + ident
    try:
        if client.get(path).status_code != 404:
            raise RuntimeError("Ownership boundary failed")
        client.get(path, headers=headers).raise_for_status()
        print("Registration and ownership passed", flush=True)
        if not live:
            return
        events = []
        with client.stream("GET", "/api/debate/stream/" + ident, headers=headers) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if line.startswith("data:"):
                    item = json.loads(line[5:])
                    name = item["event"]
                    events.append(name)
                    print(round(time.monotonic()-start, 2), name, item.get("code", ""), flush=True)
        turns = [role + "_completed" for role in ("prosecution", "defence", "judge")]
        if ([e for e in events if e in turns] != turns * 3 or
                events[-2:] != ["final_verdict_completed", "debate_completed"] or
                client.get(path + "/status", headers=headers).json()["status"] != "completed"):
            raise RuntimeError("Trial did not complete successfully")
    finally:
        client.delete(path, headers=headers).raise_for_status()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--contested", action="store_true")
    args = parser.parse_args()
    url = urlsplit(args.url)
    if url.scheme != "https" and url.hostname != "127.0.0.1":
        parser.error("Use an HTTPS origin or local loopback")
    with httpx.Client(base_url=args.url, timeout=1900) as session:
        smoke(session, args.live, args.contested)
