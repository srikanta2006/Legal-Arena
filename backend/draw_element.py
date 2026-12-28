"""Draw one fresh local case without revealing the topic or facts during development."""
import hashlib
import json
from pathlib import Path
import secrets
import sys

import draw_irac


OPTIONS = [
    ("2019", "a dispute about who actually moved a musical instrument, permission, and intent at the time of movement",
     "Is theft at the taking established?", ["IPC Section 378"]),
    ("2019", "a suspect speaking to police during custody about a hidden item, what police already knew and what they subsequently found",
     "Can the police confession or any portion be proved under the discovery exception?",
     ["IEA Section 25", "IEA Section 26", "IEA Section 27"]),
    ("2025", "a confrontation at a railway platform, the sequence of a threat and a defensive use of force, with witnesses",
     "Does private defence justify the force used given its timing and necessity?",
     ["BNS Section 34", "BNS Section 37", "BNS Section 40"]),
]


if __name__ == "__main__":
    draw_irac.TOPICS = {"holdout": secrets.choice(OPTIONS)}
    payload = json.dumps(draw_irac.draw(), indent=2).encode()
    with Path(sys.argv[1]).open("xb") as out:
        out.write(payload)
    print(hashlib.sha256(payload).hexdigest(), flush=True)
