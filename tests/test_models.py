
import pytest
from pydantic import ValidationError

from voiceguard.models import (
    CallInput,
    TranscriptSegment,
    AuditStatus,
    AuditResult,
)


def valid_call():
    return {
        "call_id": "CALL_1001",
        "agent_id": "AGENT_01",
        "customer_id": "CUSTOMER_01",
        "timestamp": "2026-12-04T10:30:00Z",
        "transcript": [
            {"speaker": "customer", "text": "Hello, I need help."},
            {"speaker": "agent", "text": "How can I help you?"},
        ],
    }


def test_valid_call_is_accepted():
    call = CallInput(**valid_call())
    assert call.call_id == "CALL_1001"
    assert len(call.transcript) == 2


def test_invalid_speaker_is_rejected():
    with pytest.raises(ValidationError):
        TranscriptSegment(speaker="unknown", text="Hello")


def test_empty_transcript_is_rejected():
    data = valid_call()
    data["transcript"] = []

    with pytest.raises(ValidationError):
        CallInput(**data)


def test_blank_call_id_is_rejected():
    data = valid_call()
    data["call_id"] = "   "

    with pytest.raises(ValidationError):
        CallInput(**data)


def test_audit_result_defaults_to_no_violations():
    result = AuditResult(
        call_id="CALL_1001",
        status=AuditStatus.SAFE,
        risk_score=0,
        policy_version="1.0",
    )

    assert result.violations == []
    assert result.requires_human_review is False
