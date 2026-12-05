
from pathlib import Path

import pytest
from pydantic import ValidationError

from voiceguard.models import (
    CallInput,
    Speaker,
    AuditStatus,
)
from voiceguard.detection.pii_detector import detect_pii
from voiceguard.engine.audit_engine import AuditEngine


POLICY_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "policies"
    / "default_policy.yaml"
)


def make_call(transcript):
    return CallInput(
        call_id="ADV_TEST_001",
        agent_id="AGENT_01",
        customer_id="CUSTOMER_01",
        timestamp="2026-12-05T10:00:00Z",
        transcript=transcript,
    )


def test_detects_pii_surrounded_by_punctuation():
    matches = detect_pii(
        "Contact: (9876543210), email: user@example.com!",
        Speaker.AGENT,
    )

    assert len(matches) == 2
    assert {match.category for match in matches} == {"PHONE", "EMAIL"}


def test_detects_multiple_pii_types_in_one_segment():
    matches = detect_pii(
        "Phone 9876543210, email user@example.com, PAN ABCDE1234F",
        Speaker.AGENT,
    )

    categories = {match.category for match in matches}

    assert categories == {"PHONE", "EMAIL", "PAN"}
    assert len(matches) == 3


def test_detects_indian_phone_with_country_code():
    matches = detect_pii(
        "Call me at +91 9876543210",
        Speaker.CUSTOMER,
    )

    assert len(matches) == 1
    assert matches[0].category == "PHONE"


def test_does_not_match_phone_or_aadhaar_inside_longer_number():
    matches = detect_pii(
        "Reference number 1198765432109",
        Speaker.AGENT,
    )

    assert matches == []


def test_multiple_segments_preserve_speaker_classification():
    engine = AuditEngine(str(POLICY_PATH))

    call = make_call([
        {
            "speaker": "customer",
            "text": "My phone number is 9876543210",
        },
        {
            "speaker": "agent",
            "text": "Your email is user@example.com",
        },
    ])

    result = engine.audit(call)

    assert result.status == AuditStatus.FLAGGED
    assert len(result.observations) == 1
    assert len(result.violations) == 1

    assert result.observations[0].speaker == Speaker.CUSTOMER
    assert result.violations[0].speaker == Speaker.AGENT


def test_invalid_empty_transcript_is_rejected():
    with pytest.raises(ValidationError):
        CallInput(
            call_id="ADV_TEST_002",
            agent_id="AGENT_01",
            customer_id="CUSTOMER_01",
            timestamp="2026-12-05T10:00:00Z",
            transcript=[],
        )


def test_non_string_detector_input_is_rejected():
    with pytest.raises(TypeError):
        detect_pii(1234567890, Speaker.AGENT)


def test_invalid_speaker_detector_input_is_rejected():
    with pytest.raises(TypeError):
        detect_pii("9876543210", "unknown")
