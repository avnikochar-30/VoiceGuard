
import pytest
from fastapi.testclient import TestClient

from voiceguard.api.main import create_app
from voiceguard.models import AuditStatus


@pytest.fixture
def client(tmp_path):
    database_path = tmp_path / "test_voiceguard.db"
    database_url = f"sqlite:///{database_path.as_posix()}"

    from pathlib import Path

    policy_path = (
        Path(__file__).resolve().parents[1]
        / "data"
        / "policies"
        / "default_policy.yaml"
    )

    app = create_app(
        database_url=database_url,
        policy_path=str(policy_path),
    )

    return TestClient(app)


def make_call(text="Hello, I need help.", speaker="customer"):
    return {
        "call_id": "CALL_API_001",
        "agent_id": "AGENT_01",
        "customer_id": "CUSTOMER_01",
        "timestamp": "2026-12-04T10:30:00Z",
        "transcript": [
            {
                "speaker": speaker,
                "text": text,
            }
        ],
    }


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_clean_call_can_be_submitted(client):
    response = client.post("/audits", json=make_call())

    assert response.status_code == 200
    assert response.json()["status"] == AuditStatus.SAFE.value


def test_agent_pii_is_flagged_by_api(client):
    response = client.post(
        "/audits",
        json=make_call(
            text="Your number is 9876543210",
            speaker="agent",
        ),
    )

    assert response.status_code == 200
    assert response.json()["status"] == AuditStatus.FLAGGED.value


def test_identical_request_is_idempotent(client):
    payload = make_call()

    first = client.post("/audits", json=payload)
    second = client.post("/audits", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json() == second.json()


def test_different_input_creates_new_audit_version(client):
    first_payload = make_call("Hello")
    second_payload = make_call("Your number is 9876543210", "agent")

    first = client.post("/audits", json=first_payload)
    second = client.post("/audits", json=second_payload)

    assert first.status_code == 200
    assert second.status_code == 200

    assert first.json()["status"] == AuditStatus.SAFE.value
    assert second.json()["status"] == AuditStatus.FLAGGED.value


def test_audit_can_be_retrieved(client):
    payload = make_call()

    client.post("/audits", json=payload)

    response = client.get("/audits/CALL_API_001")

    assert response.status_code == 200
    assert response.json()["call_id"] == "CALL_API_001"


def test_missing_audit_returns_404(client):
    response = client.get("/audits/DOES_NOT_EXIST")

    assert response.status_code == 404


def test_invalid_call_is_rejected(client):
    payload = make_call()
    payload["transcript"] = []

    response = client.post("/audits", json=payload)

    assert response.status_code == 422
