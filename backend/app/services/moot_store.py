"""Atomic public checkpoints. Never hold a database write lock during inference."""
from contextlib import contextmanager, closing
from pathlib import Path
from hashlib import sha256
import secrets
import sqlite3
import time

from fastapi import HTTPException

from app.config import settings
from app.models.moot import Session


@contextmanager
def database():
    path = Path(settings.MOOT_DB)
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=10)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS moot (
            token TEXT PRIMARY KEY, revision INTEGER, body TEXT, lease TEXT, expires REAL)""")
        db.execute("BEGIN IMMEDIATE")
        if "touched" not in {row[1] for row in db.execute("PRAGMA table_info(moot)")}:
            db.execute("ALTER TABLE moot ADD COLUMN touched REAL")
            for (old,) in db.execute("SELECT token FROM moot").fetchall():
                db.execute("UPDATE moot SET token=?, touched=? WHERE token=?", (digest(old), time.time(), old))
        if db.execute("PRAGMA user_version").fetchone()[0] < 1:
            db.execute("""UPDATE moot SET body=json_set(body,'$.debate_id',lower(hex(randomblob(16))))
                          WHERE json_extract(body,'$.debate_id') IS NULL""")
            db.execute("PRAGMA user_version=1")
        db.execute("DELETE FROM moot WHERE touched<=? AND expires<=?",
                   (time.time() - settings.MOOT_SESSION_TTL_HOURS * 3600, time.time()))
        yield db


def purge():
    if Path(settings.MOOT_DB).is_file():
        with database():
            pass


def digest(token):
    return sha256(token.encode()).hexdigest()


def delete_case(case_id):
    with database() as db:
        db.execute("DELETE FROM moot WHERE json_extract(body, '$.case.case_id')=?", (case_id,))


def delete(token):
    with database() as db:
        row = db.execute("SELECT json_extract(body,'$.debate_id') FROM moot WHERE token=?",
                         (digest(token),)).fetchone()
        if row:
            from app.observability.storage import forget
            try:
                forget(row[0])
            except Exception:
                raise HTTPException(503, "Could not clear operational records. Retry later.") from None
            db.execute("DELETE FROM moot WHERE token=?", (digest(token),))


def save_new(session):
    token = secrets.token_urlsafe(32)
    with database() as db:
        db.execute("INSERT INTO moot VALUES (?,0,?,NULL,0,?)", (digest(token), session.model_dump_json(), time.time()))
    return token


def read(token):
    token = digest(token)
    with database() as db:
        row = db.execute("SELECT body FROM moot WHERE token=?", (token,)).fetchone()
        if row:
            db.execute("UPDATE moot SET touched=? WHERE token=?", (time.time(), token))
    if not row:
        raise HTTPException(404, "Session not found.")
    return Session.model_validate_json(row[0])


@contextmanager
def checkpoint(token, revision):
    token = digest(token)
    lease = secrets.token_hex(16)
    with database() as db:
        changed = db.execute("""UPDATE moot SET lease=?, expires=?
            WHERE token=? AND revision=? AND expires<=?""",
            (lease, time.time()+settings.TRIAL_TIMEOUT_SECONDS, token, revision, time.time())).rowcount
        if not changed:
            raise HTTPException(409, "This turn is in progress or already saved. Refresh the session.")
        body = db.execute("SELECT body FROM moot WHERE token=?", (token,)).fetchone()[0]
    try:
        session = Session.model_validate_json(body)
        yield session
        session.revision += 1
        with database() as db:
            if not db.execute("""UPDATE moot SET revision=?,body=?,touched=?,lease=NULL,expires=0
                    WHERE token=? AND lease=? AND revision=?""",
                    (session.revision, session.model_dump_json(), time.time(), token, lease, revision)).rowcount:
                raise HTTPException(409, "Session changed. Refresh before retrying.")
    finally:
        with database() as db:
            db.execute("UPDATE moot SET lease=NULL,expires=0 WHERE token=? AND lease=?", (token, lease))
