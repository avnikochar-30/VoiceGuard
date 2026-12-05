
from pathlib import Path

import voiceguard.engine.audit_engine as audit_module
from voiceguard.models import CallInput, AuditStatus
from voiceguard.engine.audit_engine import AuditEngine


POLICY_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "policies"
    / "default_policy.yaml"
)


def make_call(transcript):
    return CallInput(
        call_id="CALL_1001",
        agent_id="AGENT_01",
        customer_id="CUSTOMER_01",
        timestamp="2026-12-04T10:30:00Z",
        transcript=transcript,
    )


def test_agent_pii_produces_flagged_audit():
    engine = AuditEngine(str(POLICY_PATH))
    call = make_call([
        {"speaker": "agent", "text": "Your number is 9876543210"}
    ])

    result = engine.audit(call)

    assert result.status == AuditStatus.FLAGGED
    assert result.risk_score == 75
    assert len(result.violations) == 1
    assert result.violations[0].policy_id == "PII-001"


def test_customer_pii_is_observation_not_violation():
    engine = AuditEngine(str(POLICY_PATH))
    call = make_call([
        {"speaker": "customer", "text": "My number is 9876543210"}
    ])

    result = engine.audit(call)

    assert result.status == AuditStatus.SAFE
    assert result.risk_score == 0
    assert result.violations == []
    assert len(result.observations) == 1
    assert result.observations[0].category == "PHONE"


def test_clean_call_is_safe():
    engine = AuditEngine(str(POLICY_PATH))
    call = make_call([
        {"speaker": "customer", "text": "I need help with my account."},
        {"speaker": "agent", "text": "Certainly, how can I help?"},
    ])

    result = engine.audit(call)

    assert result.status == AuditStatus.SAFE
    assert result.risk_score == 0
    assert result.violations == []
    assert result.observations == []


def test_audit_result_contains_policy_version():
    engine = AuditEngine(str(POLICY_PATH))
    call = make_call([
        {"speaker": "customer", "text": "Hello"}
    ])

    result = engine.audit(call)

    assert result.policy_version == "1.0"


def test_every_finding_has_evidence_and_policy_reference():
    engine = AuditEngine(str(POLICY_PATH))
    call = make_call([
        {"speaker": "agent", "text": "Your number is 9876543210"}
    ])

    result = engine.audit(call)

    assert result.violations

    for violation in result.violations:
        assert violation.evidence.strip()
        assert violation.policy_id.strip()
        assert violation.category.strip()


def test_detector_failure_never_returns_safe(monkeypatch):
    engine = AuditEngine(str(POLICY_PATH))

    def failing_detector(text, speaker):
        raise RuntimeError("Simulated detector failure")

    monkeypatch.setattr(
        audit_module,
        "detect_pii",
        failing_detector,
    )

    call = make_call([
        {"speaker": "customer", "text": "Hello"}
    ])

    result = engine.audit(call)

    assert result.status == AuditStatus.PROCESSING_FAILED
    assert result.requires_human_review is True
    assert result.error_code == "AUDIT_PROCESSING_ERROR"


def test_multiple_findings_do_not_overinflate_risk():
    engine = AuditEngine(str(POLICY_PATH))
    call = make_call([
        {
            "speaker": "agent",
            "text": "Email user@example.com and call 9876543210",
        }
    ])

    result = engine.audit(call)

    assert len(result.violations) == 2
    assert result.risk_score == 75


def test_customer_and_agent_pii_are_classified_separately():
    engine = AuditEngine(str(POLICY_PATH))
    call = make_call([
        {"speaker": "customer", "text": "My number is 9876543210"},
        {"speaker": "agent", "text": "Your email is user@example.com"},
    ])

    result = engine.audit(call)

    assert result.status == AuditStatus.FLAGGED
    assert len(result.observations) == 1
    assert len(result.violations) == 1
    assert result.violations[0].speaker.value == "agent"
