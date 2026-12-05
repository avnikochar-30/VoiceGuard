
from pathlib import Path

import pytest

from voiceguard.models import Speaker
from voiceguard.detection.pii_detector import detect_pii
from voiceguard.engine.policy_engine import PolicyEngine


POLICY_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "policies"
    / "default_policy.yaml"
)


def write_policy(tmp_path, content):
    policy_file = tmp_path / "test_policy.yaml"
    policy_file.write_text(content, encoding="utf-8")
    return str(policy_file)


def test_agent_pii_is_flagged():
    engine = PolicyEngine(str(POLICY_PATH))
    matches = detect_pii(
        "Your number is 9876543210",
        Speaker.AGENT,
    )

    violations = engine.evaluate(matches)

    assert len(violations) == 1
    assert violations[0].policy_id == "PII-001"


def test_customer_pii_is_not_an_agent_policy_violation():
    engine = PolicyEngine(str(POLICY_PATH))
    matches = detect_pii(
        "My number is 9876543210",
        Speaker.CUSTOMER,
    )

    violations = engine.evaluate(matches)

    assert violations == []


def test_no_pii_produces_no_violations():
    engine = PolicyEngine(str(POLICY_PATH))

    violations = engine.evaluate([])

    assert violations == []


def test_duplicate_policy_ids_are_rejected(tmp_path):
    content = """
policy_version: "1.0"
rules:
  - policy_id: "PII-001"
    name: "Rule One"
    category: "PII_EXPOSURE"
    severity: "HIGH"
    applies_to: "agent"
    description: "First rule"
  - policy_id: "PII-001"
    name: "Rule Two"
    category: "PII_EXPOSURE"
    severity: "HIGH"
    applies_to: "agent"
    description: "Second rule"
"""

    with pytest.raises(ValueError, match="Duplicate policy ID"):
        PolicyEngine(write_policy(tmp_path, content))


def test_invalid_severity_is_rejected(tmp_path):
    content = """
policy_version: "1.0"
rules:
  - policy_id: "PII-001"
    name: "Rule One"
    category: "PII_EXPOSURE"
    severity: "EXTREME"
    applies_to: "agent"
    description: "Invalid severity"
"""

    with pytest.raises(ValueError, match="Invalid severity"):
        PolicyEngine(write_policy(tmp_path, content))


def test_invalid_speaker_is_rejected(tmp_path):
    content = """
policy_version: "1.0"
rules:
  - policy_id: "PII-001"
    name: "Rule One"
    category: "PII_EXPOSURE"
    severity: "HIGH"
    applies_to: "admin"
    description: "Invalid speaker"
"""

    with pytest.raises(ValueError, match="Invalid speaker"):
        PolicyEngine(write_policy(tmp_path, content))


def test_missing_required_field_is_rejected(tmp_path):
    content = """
policy_version: "1.0"
rules:
  - policy_id: "PII-001"
    name: "Rule One"
    category: "PII_EXPOSURE"
    severity: "HIGH"
    applies_to: "agent"
"""

    with pytest.raises(ValueError, match="missing fields"):
        PolicyEngine(write_policy(tmp_path, content))


def test_malformed_yaml_is_rejected(tmp_path):
    content = """
policy_version: "1.0"
rules:
  - policy_id: [broken
"""

    with pytest.raises(ValueError, match="Invalid YAML"):
        PolicyEngine(write_policy(tmp_path, content))


def test_empty_policy_file_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="mapping"):
        PolicyEngine(write_policy(tmp_path, ""))
