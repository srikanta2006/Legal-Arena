"""Single-process anonymous case capabilities. Public records contain no credentials."""
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from hashlib import sha256
from secrets import compare_digest, token_urlsafe
from threading import RLock
from uuid import uuid4

from app.boundary import Failure
from app.config import settings
from app.models.schemas import Case, CaseCreate


@dataclass
class Record:
    case: Case
    expires: datetime
    digest: bytes
    status: str = "registered"
    trial_id: str | None = None


_cases_db: dict[str, Record] = {}
lock = RLock()


def purge():
    now = datetime.now(timezone.utc)
    with lock:
        for key, record in list(_cases_db.items()):
            if record.expires <= now and record.status != "running":
                del _cases_db[key]


def register(data: CaseCreate):
    purge()
    now = datetime.now(timezone.utc)
    case = Case(**data.model_dump(), case_id=str(uuid4()), created_at=now)
    token = token_urlsafe(32)
    record = Record(case, now + timedelta(hours=settings.CASE_TTL_HOURS), sha256(token.encode()).digest())
    with lock:
        _cases_db[case.case_id] = record
    return record, token


def create_case(case_data: CaseCreate) -> Case:
    return register(case_data)[0].case


def get_case(case_id: str):
    with lock:
        record = _cases_db.get(case_id)
        return record.case if record else None


def authorize(case_id, token):
    with lock:
        record = _cases_db.get(case_id)
        if not record or not compare_digest(record.digest, sha256(token.encode()).digest()):
            raise Failure(404, "CASE_NOT_FOUND", "Case not found.")
        if record.expires <= datetime.now(timezone.utc):
            if record.status != "running":
                del _cases_db[case_id]
            raise Failure(410, "SESSION_EXPIRED", "Case expired.")
        return record
