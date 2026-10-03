import uuid
from datetime import datetime, timezone
from app.models.schemas import Case, CaseCreate

# In-memory store for initial Phase 2 implementation
_cases_db = {}

def create_case(case_data: CaseCreate) -> Case:
    case_id = str(uuid.uuid4())
    new_case = Case(
        **case_data.model_dump(),
        case_id=case_id,
        created_at=datetime.now(timezone.utc)
    )
    _cases_db[case_id] = new_case
    return new_case

def get_case(case_id: str) -> Case | None:
    return _cases_db.get(case_id)
