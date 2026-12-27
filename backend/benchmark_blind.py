"""Draw one fictional record per pair once, then replay the sealed set on both servers."""
import argparse
import json
from pathlib import Path
import secrets

import httpx
from benchmark_scenarios import SCENARIOS, run, scenario


PAIRS = [
    ("property", "Does the transfer establish theft, and how does consent affect that conclusion?",
     ["IPC Section 378", "IPC Section 403"],
     ["A visitor removed a violin from its case to sell it for personal gain. The musician expressly refused permission. A guard intercepted the visitor at the exit.",
      "A mechanic accepted a bicycle for repair with the owner's permission. The mechanic planned to repair it and hand it back. A flood destroyed the bicycle overnight."]),
    ("custody", "Can the prosecution prove this police confession using the discovery exception?",
     ["IEA Section 25", "IEA Section 26", "IEA Section 27"],
     ["Police had already seized a ledger on Monday. In police custody on Tuesday a suspect confessed to police and named the same ledger location. The statement led to no new discovery. No magistrate attended.",
      "A detainee confessed to a constable and described where a missing seal lay buried. Acting only on that information, officers unearthed the seal for the first time. No magistrate attended."]),
    ("protection", "How does the timing of the danger affect private defence and the necessity of force?",
     ["BNS Section 34", "BNS Section 37", "BNS Section 40"],
     ["An intruder advanced with a knife. A resident shoved the intruder away as the blade approached. The resident immediately stopped when the knife fell.",
      "A passenger threatened a conductor with a metal bar. Guards restrained the passenger and locked the bar away. Ten minutes later the conductor punched the restrained passenger in retaliation."]),
    ("proof", "Does the circumstantial evidence exclude alternative explanations for the loss?",
     ["IEA Section 101", "IEA Section 106"],
     ["A warehouse audit showed boxes missing. A badge assigned to the accused was used that night. The badge had been reported lost a week earlier. No camera recorded the entrant.",
      "A cashier closed the till before a shortage was found. The manager also opened the till after closing. A reconciliation error was documented earlier that day. Nobody saw cash being removed."]),
]


def draw():
    return {name: scenario(f"Fictional record {i}", secrets.choice(options), question, *laws)
            for i, (name, question, laws, options) in enumerate(PAIRS, 1)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--port", type=int, default=8011)
    args = parser.parse_args()
    if not args.output:
        with args.manifest.open("x", encoding="utf8") as out:
            json.dump(draw(), out, indent=2)
    else:
        records = json.loads(args.manifest.read_text(encoding="utf8"))
        args.output.mkdir(parents=True, exist_ok=False)
        SCENARIOS.update(records)
        with httpx.Client(base_url=f"http://127.0.0.1:{args.port}/api/", timeout=600, trust_env=False) as client:
            for name in records:
                run(client, name, args.output)
