from datetime import datetime, timezone

from fastapi.testclient import TestClient

import main


class FakeCursor:
    def __init__(self, row):
        self.row = row

    def fetchone(self):
        return self.row

    def fetchall(self):
        return self.row


class FakeConnection:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, query, params=None):
        if "SELECT 1" in query:
            return FakeCursor((1,))
        if "INSERT INTO participants" in query:
            return FakeCursor((101, datetime.now(timezone.utc)))
        if "INSERT INTO feedback" in query:
            return FakeCursor((202, datetime.now(timezone.utc)))
        if "COUNT(*) FROM participants" in query:
            return FakeCursor((1,))
        if "COUNT(*) FROM feedback WHERE status" in query:
            return FakeCursor((1,))
        if "COUNT(*) FROM feedback" in query:
            return FakeCursor((2,))
        if "SELECT id,category,message,status" in query:
            return FakeCursor([(202, "general", "A constructive suggestion", "pending", datetime.now(timezone.utc))])
        raise AssertionError("Unexpected SQL in test: " + query)


def fake_db():
    return FakeConnection()


def test_status_does_not_expose_secrets():
    with TestClient(main.app) as client:
        response = client.get("/api/v1/status")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "database_url" not in body
    assert "admin_token" not in body


def test_registration_requires_consent():
    with TestClient(main.app) as client:
        response = client.post("/api/v1/participants", json={
            "name": "Test Participant",
            "email": "participant@example.org",
            "interest": "Volunteering",
            "consent": False,
            "privacy_notice_version": "2026-12-15"
        })
    assert response.status_code == 400


def test_registration_saves_minimal_data(monkeypatch):
    monkeypatch.setattr(main, "db", fake_db)
    with TestClient(main.app) as client:
        response = client.post("/api/v1/participants", json={
            "name": "Test Participant",
            "email": "participant@example.org",
            "lga": "Ibadan North",
            "interest": "Volunteering",
            "message": "I want to help",
            "consent": True,
            "privacy_notice_version": "2026-12-15"
        })
    assert response.status_code == 201
    assert response.json()["accepted"] is True


def test_feedback_requires_consent():
    with TestClient(main.app) as client:
        response = client.post("/api/v1/feedback", json={
            "message": "A useful suggestion",
            "category": "general",
            "consent": False
        })
    assert response.status_code == 400


def test_feedback_submission(monkeypatch):
    monkeypatch.setattr(main, "db", fake_db)
    with TestClient(main.app) as client:
        response = client.post("/api/v1/feedback", json={
            "message": "A constructive suggestion",
            "category": "general",
            "consent": True
        })
    assert response.status_code == 201
    assert response.json()["accepted"] is True


def test_admin_requires_bearer_token(monkeypatch):
    monkeypatch.setattr(main, "ADMIN_TOKEN", "test-secret")
    with TestClient(main.app) as client:
        response = client.get("/api/v1/admin/overview")
    assert response.status_code == 401


def test_admin_overview_with_token(monkeypatch):
    monkeypatch.setattr(main, "ADMIN_TOKEN", "test-secret")
    monkeypatch.setattr(main, "db", fake_db)
    with TestClient(main.app) as client:
        response = client.get("/api/v1/admin/overview", headers={"Authorization": "Bearer test-secret"})
    assert response.status_code == 200
    assert response.json() == {"participants": 1, "feedback": 2, "pending_feedback": 1}



def test_readiness_requires_database_and_admin(monkeypatch):
    monkeypatch.setattr(main, "ensure_schema", lambda: None)
    monkeypatch.setattr(main, "DATABASE_URL", "postgresql://configured")
    monkeypatch.setattr(main, "ADMIN_TOKEN", "test-secret")
    monkeypatch.setattr(main, "db", fake_db)
    with TestClient(main.app) as client:
        response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_readiness_fails_without_database(monkeypatch):
    monkeypatch.setattr(main, "ensure_schema", lambda: None)
    monkeypatch.setattr(main, "DATABASE_URL", "")
    monkeypatch.setattr(main, "ADMIN_TOKEN", "test-secret")
    with TestClient(main.app) as client:
        response = client.get("/api/v1/health/ready")
    assert response.status_code == 503
