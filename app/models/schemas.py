from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, Field


class DocumentChunk(BaseModel):
    chunk_id: str
    source_file: str
    section: str
    content: str


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=1000, description="User question for the protocol copilot")


class Citation(BaseModel):
    chunk_id: str
    source_file: str
    section: str
    score: float
    excerpt: str


class AskResponse(BaseModel):
    decision_id: str
    status: Literal["ANSWERED", "REFUSED_NO_EVIDENCE", "CLINICAL_REFERRAL_REQUIRED"]
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    triggered_rules: list[str] = Field(default_factory=list)
    ruleset_version: str = "rag-gov-v1.0"
    audit_hash: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
