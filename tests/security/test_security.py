"""Security tests for write authorization and malformed inputs."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_reject_approval_without_authentication() -> None:
    response = client.post("/agent/reject/nonexistent-thread")

    assert response.status_code in {401, 403}


def test_reject_approval_without_required_role() -> None:
    response = client.post(
        "/agent/reject/nonexistent-thread",
        headers={"Authorization": "Bearer change-me-for-local-use", "X-Approval-Role": "viewer"},
    )

    assert response.status_code == 403


def test_malformed_ticket_is_rejected() -> None:
    response = client.post(
        "/tickets",
        json={"title": "x", "description": "bad", "requester": "x"},
    )

    assert response.status_code == 422
