"""Run against the Compose stack: pytest -m integration.
Uses synthetic users and verifies object-level authorization (IDOR resistance).
"""
import os
import uuid
import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.integration

@pytest.fixture(scope="module")
def client():
    from app.main import app
    with TestClient(app) as test_client:
        yield test_client

def test_missing_authentication_is_rejected(client):
    response = client.get(f"/api/jobs/{uuid.uuid4()}")
    assert response.status_code == 401

def test_user_cannot_read_another_users_job(client):
    token_a = os.environ["DEMO_USER_TOKEN"]
    token_b = os.environ["SECOND_DEMO_USER_TOKEN"]
    created = client.post("/api/generate", headers={
        "Authorization": f"Bearer {token_a}", "Idempotency-Key": f"idor-{uuid.uuid4()}"
    }, json={"prompt": "Synthetic IDOR authorization test"})
    assert created.status_code == 202, created.text
    job_id = created.json()["job_id"]
    denied = client.get(f"/api/jobs/{job_id}", headers={"Authorization": f"Bearer {token_b}"})
    assert denied.status_code == 404

def test_metrics_endpoint_requires_token(client):
    assert client.get("/metrics").status_code == 401
    token = os.environ["METRICS_TOKEN"]
    assert client.get("/metrics", headers={"Authorization": f"Bearer {token}"}).status_code == 200


def test_idempotency_key_cannot_be_reused_for_different_payload(client):
    token = os.environ["DEMO_USER_TOKEN"]
    key = f"idempotency-{uuid.uuid4()}"
    headers = {"Authorization": f"Bearer {token}", "Idempotency-Key": key}
    first = client.post("/api/generate", headers=headers, json={"prompt": "First synthetic request"})
    second = client.post("/api/generate", headers=headers, json={"prompt": "Different synthetic request"})
    assert first.status_code == 202
    assert second.status_code == 409


def test_authenticated_job_reads_are_rate_limited(client):
    token = os.environ["SECOND_DEMO_USER_TOKEN"]
    headers = {"Authorization": f"Bearer {token}"}
    statuses = [client.get(f"/api/jobs/{uuid.uuid4()}", headers=headers).status_code for _ in range(65)]
    assert 429 in statuses


def test_frontend_bundle_uses_same_origin_api_configuration(client):
    page = client.get("/")
    script = client.get("/static/app.js")
    assert page.status_code == 200
    assert script.status_code == 200
    assert "window.location.origin" in script.text
    assert "http://localhost:8000" not in script.text
