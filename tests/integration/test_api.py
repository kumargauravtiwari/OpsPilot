"""FastAPI integration tests using the mock ticket backend."""

from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app, create_app

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_configured_frontend_origin_is_allowed(monkeypatch) -> None:
    origin = "https://opspilot-frontend-pth5.onrender.com"
    monkeypatch.setenv("FRONTEND_URL", origin)
    get_settings.cache_clear()
    try:
        configured_client = TestClient(create_app())
        response = configured_client.options(
            "/health",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
            },
        )
    finally:
        get_settings.cache_clear()

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin


def test_create_and_get_ticket() -> None:
    created = client.post(
        "/tickets",
        json={
            "title": "Laptop monitor issue",
            "description": "The external monitor flickers and loses image intermittently.",
            "requester": "employee@example.com",
        },
    )

    assert created.status_code == 201
    ticket_id = created.json()["ticket_id"]
    fetched = client.get(f"/tickets/{ticket_id}")
    assert fetched.status_code == 200


def test_process_and_reject_security_ticket() -> None:
    created = client.post(
        "/tickets",
        json={
            "title": "Phishing page compromise",
            "description": "A user entered credentials on a suspected phishing page.",
            "requester": "employee@example.com",
        },
    )
    ticket_id = created.json()["ticket_id"]
    processed = client.post("/agent/process", json={"ticket_id": ticket_id})

    assert processed.status_code == 200
    thread_id = processed.json()["thread_id"]
    assert processed.json()["approval_pending"] is True

    rejected = client.post(
        f"/agent/reject/{thread_id}",
        headers={
            "Authorization": "Bearer change-me-for-local-use",
            "X-Approval-Role": "support_approver",
        },
    )
    assert rejected.status_code == 200
    assert rejected.json()["approved"] is False


def test_process_and_approve_security_ticket() -> None:
    created = client.post(
        "/tickets",
        json={
            "title": "Confirmed malware compromise",
            "description": "Malware was detected on a managed workstation.",
            "requester": "employee@example.com",
        },
    )
    ticket_id = created.json()["ticket_id"]
    processed = client.post("/agent/process", json={"ticket_id": ticket_id})

    assert processed.status_code == 200
    thread_id = processed.json()["thread_id"]

    approved = client.post(
        f"/agent/approve/{thread_id}",
        headers={
            "Authorization": "Bearer change-me-for-local-use",
            "X-Approval-Role": "support_approver",
        },
    )

    assert approved.status_code == 200
    assert approved.json()["approved"] is True
    assert approved.json()["action_executed"] is True
