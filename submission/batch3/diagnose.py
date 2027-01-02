"""Replay only the deterministic mapping from retrieved IDs to candidate rules."""
import csv
from report import HERE, CODE, RUNS, fingerprint
from score_evaluation import read_inputs
from app.agents.courtroom import candidate_rules
from app.rag.citations import evidence

if fingerprint() != CODE:
    raise ValueError("Frozen code changed")

rows = []
for folder in sorted(RUNS.glob("research3-*")):
    plan, catalog, cases, _, selected, _, jobs, _ = read_inputs(folder)
    for key in selected:
        result = jobs[key+"-r1"]
        if not result or not result.rounds:
            continue
        case = cases[key][0].to_case()
        state = dict(case_facts=case.facts, legal_question=case.legal_question,
                     applicable_laws=case.applicable_laws)
        counts = []
        for row in result.rounds:
            for turn in (row.prosecution, row.defence):
                allowed = evidence([catalog[k] for k in turn.retrieved_chunks])
                counts.append(len(candidate_rules(state, allowed)))
        assert len(counts) == 6
        rows.append(dict(provider=plan["provider"], split=plan["split"], case=key,
                         status=result.status, empty_turns=counts.count(0),
                         minimum=min(counts), maximum=max(counts)))

with (HERE/"rule-counts.csv").open("w", encoding="utf8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
