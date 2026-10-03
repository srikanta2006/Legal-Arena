from pydantic import BaseModel, Field
from typing import List
from datetime import datetime

class HealthResponse(BaseModel):
    status: str = "ok"

class CaseCreate(BaseModel):
    title: str = Field(..., description="Title of the case")
    facts: str = Field(..., description="Facts of the case")
    legal_question: str = Field(..., description="The main legal question to resolve")
    jurisdiction: str = Field(..., description="Jurisdiction of the case (e.g. India)")
    applicable_laws: List[str] = Field(..., description="List of applicable laws or acts")

class Case(CaseCreate):
    case_id: str
    created_at: datetime
