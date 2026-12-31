"""Local diagnostic. Compare paired scripted graph runs, no provider or legal index."""
from contextlib import ExitStack
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter, sleep
from unittest.mock import patch
from uuid import uuid4

from app import observability as obs
from app.config import settings
from app.graph import debate_graph as graph
from app.observability.storage import writer, database


def scripted(**fields):
    def call(state):
        with obs.span("model", model="fixture"):
            sleep(.025)
        return fields
    return call


def run(enabled):
    settings.OBSERVABILITY_ENABLED = enabled
    start = perf_counter()
    with obs.scope(mode="simulation", debate_id=uuid4().hex):
        obs.emit("trial_started", status="started")
        result = graph.create_debate_graph().invoke(dict(
            case_facts="Test", legal_question="Question", applicable_laws=[], round_number=1, max_rounds=3))
        assert result["final_verdict_details"]["verdict"] == "Test"
        obs.emit("trial_finished", latency_ms=obs.elapsed(start))
    return obs.elapsed(start)


def main():
    samples = {True:[], False:[]}
    with TemporaryDirectory() as folder, ExitStack() as stack:
        stack.enter_context(patch.object(settings, "OBSERVABILITY_DB", str(Path(folder)/"events.sqlite3")))
        stack.enter_context(patch.object(settings, "OBSERVABILITY_ENABLED", True))
        stack.enter_context(patch.multiple(graph,
            prosecution_node=scripted(prosecution_argument="First"),
            defence_node=scripted(defence_argument="Second"),
            judge_node=scripted(judge_observations="Reviewed"),
            final_verdict_node=scripted(final_verdict_details={"verdict":"Test"})))
        with writer():
            run(False)
            run(True)
            for flag in [False, True, True, False]*5:
                samples[flag].append(run(flag))
        off, on = (median(samples[k]) for k in (False,True))
        with database() as db:
            count = db.execute("SELECT count(*) FROM events").fetchone()[0]
        print(f"10 pairs, median ms off={off:.2f} on={on:.2f} difference={100*(on/off-1):.2f}% "
              f"stored={count} dropped={obs.dropped}")


if __name__ == "__main__":
    main()
