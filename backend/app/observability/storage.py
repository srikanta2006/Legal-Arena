"""One bounded writer per process. SQLite is separate from court checkpoints."""
from contextlib import contextmanager, closing
from pathlib import Path
from queue import Empty, Queue
from threading import Event, Thread
from time import time
import sqlite3

from app import observability as obs
from app.config import settings


@contextmanager
def database():
    path = Path(settings.OBSERVABILITY_DB)
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=1)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS events(
            ts REAL, case_key TEXT, debate TEXT, body TEXT NOT NULL)""")
        db.execute("CREATE INDEX IF NOT EXISTS timeline ON events(debate,ts)")
        db.execute("CREATE INDEX IF NOT EXISTS by_case ON events(case_key)")
        db.execute("CREATE INDEX IF NOT EXISTS chronological ON events(ts)")
        db.execute("CREATE TABLE IF NOT EXISTS removed(key TEXT PRIMARY KEY, ts REAL)")
        yield db


def forget(key):
    # Tombstones also block pending writes and late callbacks after deletion.
    if not settings.OBSERVABILITY_ENABLED and not Path(settings.OBSERVABILITY_DB).exists():
        return
    with database() as db:
        db.execute("INSERT OR REPLACE INTO removed VALUES (?,?)", (key, time()))
        db.execute("DELETE FROM events WHERE case_key=? OR debate=?", (key,key))


def save(batch):
    cutoff = time() - settings.OBSERVABILITY_RETENTION_DAYS * 86400
    with database() as db:
        db.execute("DELETE FROM events WHERE ts<?", (cutoff,))
        db.execute("DELETE FROM removed WHERE ts<?", (cutoff,))
        db.executemany("""INSERT INTO events SELECT ?,?,?,? WHERE NOT EXISTS
            (SELECT 1 FROM removed WHERE key IN (?,?))""",
            [(e.timestamp.timestamp(), e.case_id, e.debate_id, e.model_dump_json(exclude_none=True),
              e.case_id, e.debate_id) for e in batch])


class Writer:
    def __init__(self):
        self.queue = Queue(settings.OBSERVABILITY_QUEUE_SIZE)
        self.stop = Event()
        self.wake = Event()
        self.thread = Thread(target=self.run, daemon=True, name="court-events")

    def push(self, item):
        self.queue.put_nowait(item)
        if self.queue.qsize() >= 128 or item.event == "trial_finished":
            self.wake.set()

    def run(self):
        sweep = 0
        while not self.stop.is_set() or not self.queue.empty():
            if not self.stop.is_set():
                self.wake.wait(settings.OBSERVABILITY_FLUSH_SECONDS)
            self.wake.clear()
            batch = []
            try:
                while len(batch) < 512:
                    batch.append(self.queue.get_nowait())
            except Empty:
                pass
            if batch or time() >= sweep:
                try:
                    save(batch)
                except Exception:
                    obs.dropped += max(1,len(batch))
                    obs.log.warning('{"event":"telemetry_storage_unavailable"}')
                sweep = time()+3600
            if not self.queue.empty():
                self.wake.set()


@contextmanager
def writer():
    if not settings.OBSERVABILITY_ENABLED or obs.sink is not None:
        yield
        return
    worker = Writer()
    worker.thread.start()
    obs.sink = worker.push
    try:
        yield
    finally:
        obs.sink = None
        worker.stop.set()
        worker.wake.set()
        worker.thread.join(timeout=4)
        if worker.thread.is_alive():
            obs.dropped += 1
