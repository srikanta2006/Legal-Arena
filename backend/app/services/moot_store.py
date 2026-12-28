"""Atomic public checkpoints. Never hold a database write lock during inference."""
from contextlib import contextmanager, closing
from pathlib import Path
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
        yield db


def save_new(session):
    token = secrets.token_urlsafe(32)
    with database() as db:
        db.execute("INSERT INTO moot VALUES (?,0,?,NULL,0)", (token, session.model_dump_json()))
    return token


def read(token):
    with database() as db:
        row = db.execute("SELECT body FROM moot WHERE token=?", (token,)).fetchone()
    if not row:
        raise HTTPException(404, "Session not found.")
    return Session.model_validate_json(row[0])


@contextmanager
def checkpoint(token, revision):
    lease = secrets.token_hex(16)
    with database() as db:
        changed = db.execute("""UPDATE moot SET lease=?, expires=?
            WHERE token=? AND revision=? AND expires<=?""",
            (lease, time.time()+600, token, revision, time.time())).rowcount
        if not changed:
            raise HTTPException(409, "This turn is in progress or already saved. Refresh the session.")
        body = db.execute("SELECT body FROM moot WHERE token=?", (token,)).fetchone()[0]
    try:
        session = Session.model_validate_json(body)
        yield session
        session.revision += 1
        with database() as db:
            if not db.execute("""UPDATE moot SET revision=?,body=?,lease=NULL,expires=0
                    WHERE token=? AND lease=? AND revision=?""",
                    (session.revision, session.model_dump_json(), token, lease, revision)).rowcount:
                raise HTTPException(409, "Session changed. Refresh before retrying.")
    finally:
        with database() as db:
            db.execute("UPDATE moot SET lease=NULL,expires=0 WHERE token=? AND lease=?", (token, lease))
