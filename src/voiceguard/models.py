
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Speaker(str, Enum):
    CUSTOMER = "customer"
    AGENT = "agent"


class AuditStatus(str, Enum):
    SAFE = "SAFE"
    FLAGGED = "FLAGGED"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    PROCESSING_FAILED = "PROCESSING_FAILED"


class Severity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class TranscriptSegment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    speaker: Speaker
    text: str = Field(min_length=1, max_length=10000)

    @field_validator("text")
    @classmethod
    def validate_text(cls, value):
        if not value.strip():
            raise ValueError("Transcript text cannot be blank")
        return value


class CallMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    channel: str = "voice"
    language: str = "en"


class CallInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    call_id: str = Field(min_length=1, max_length=128)
    agent_id: str = Field(min_length=1, max_length=128)
    customer_id: str = Field(min_length=1, max_length=128)

    timestamp: datetime
    transcript: list[TranscriptSegment] = Field(min_length=1, max_length=1000)
    metadata: CallMetadata = Field(default_factory=CallMetadata)

    @field_validator("call_id", "agent_id", "customer_id")
    @classmethod
    def validate_identifiers(cls, value):
        if not value.strip():
            raise ValueError("Identifier cannot be blank")
        return value


class Violation(BaseModel):
    category: str
    severity: Severity
    speaker: Speaker
    evidence: str
    confidence: float = Field(ge=0.0, le=1.0)
    policy_id: str


class PIIObservation(BaseModel):
    category: str
    speaker: Speaker
    evidence: str


class AuditResult(BaseModel):
    call_id: str
    status: AuditStatus
    risk_score: float = Field(ge=0, le=100)
    violations: list[Violation] = Field(default_factory=list)
    observations: list[PIIObservation] = Field(default_factory=list)
    requires_human_review: bool = False
    policy_version: str
    audited_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    error_code: Optional[str] = None
