from contextlib import contextmanager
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
        if "CREATE TABLE" in query or "CREATE INDEX" in query:
            return FakeCursor(None)
        raise AssertionError("Unexpected SQL in test: " + query)


class FakePool:
    def __init__(self, *args, **kwargs):
        pass

    @contextmanager
    def connection(self, timeout=None):
        yield FakeConnection()

    def open(self, wait=True, timeout=None):
        pass

    def close(self):
        pass


def setup_pool(monkeypatch):
    monkeypatch.setattr(main, "pool", FakePool())


def test_status_does_not_expose_secrets():
    with TestClient(main.app) as client:
        response = client.get("/api/v1/status")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "database_url" not in body
    assert "admin_token" not in body


def test_liveness_is_database_independent():
    with TestClient(main.app) as client:
        response = client.get("/api/v1/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


def test_registration_requires_consent():
    with TestClient(main.app) as client:
        response = client.post("/api/v1/participants", json={
            "name": "Test Participant", "email": "participant@example.org",
            "interest": "Volunteering", "consent": False,
            "privacy_notice_version": "2026-12-15"
        })
    assert response.status_code == 400


def test_registration_saves_minimal_data(monkeypatch):
    setup_pool(monkeypatch)
    with TestClient(main.app) as client:
        response = client.post("/api/v1/participants", json={
            "name": "Test Participant", "email": "participant@example.org",
            "lga": "Ibadan North", "interest": "Volunteering",
            "message": "I want to help", "consent": True,
            "privacy_notice_version": "2026-12-15"
        })
    assert response.status_code == 201
    assert response.json()["accepted"] is True
    assert response.headers.get("x-request-id")


def test_registration_fails_cleanly_without_database(monkeypatch):
    monkeypatch.setattr(main, "pool", None)
    with TestClient(main.app) as client:
        response = client.post("/api/v1/participants", json={
            "name": "Test Participant", "email": "participant@example.org",
            "interest": "Volunteering", "consent": True,
            "privacy_notice_version": "2026-12-15"
        })
    assert response.status_code == 503


def test_feedback_requires_consent():
    with TestClient(main.app) as client:
        response = client.post("/api/v1/feedback", json={
            "message": "A useful suggestion", "category": "general", "consent": False
        })
    assert response.status_code == 400


def test_feedback_submission(monkeypatch):
    setup_pool(monkeypatch)
    with TestClient(main.app) as client:
        response = client.post("/api/v1/feedback", json={
            "message": "A constructive suggestion", "category": "general", "consent": True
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
    setup_pool(monkeypatch)
    with TestClient(main.app) as client:
        response = client.get("/api/v1/admin/overview", headers={"Authorization": "Bearer test-secret"})
    assert response.status_code == 200
    assert response.json() == {"participants": 1, "feedback": 2, "pending_feedback": 1}


def test_readiness_requires_database_and_admin(monkeypatch):
    monkeypatch.setattr(main, "DATABASE_URL", "postgresql://configured")
    monkeypatch.setattr(main, "ADMIN_TOKEN", "test-secret")
    monkeypatch.setattr(main, "SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setattr(main, "SUPABASE_ANON_KEY", "public-test-key")
    monkeypatch.setattr(main, "ConnectionPool", FakePool)
    with TestClient(main.app) as client:
        response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_readiness_fails_without_database(monkeypatch):
    monkeypatch.setattr(main, "DATABASE_URL", "")
    monkeypatch.setattr(main, "ADMIN_TOKEN", "test-secret")
    with TestClient(main.app) as client:
        response = client.get("/api/v1/health/ready")
    assert response.status_code == 503



def test_public_media_feed_does_not_expose_account_identifiers(monkeypatch):
    class MediaConnection:
        def execute(self, query, params=None):
            assert "WHERE status='published'" in query
            return FakeCursor([
                (7, "11111111-1111-4111-8111-111111111111", "user/file.jpg",
                 "photo", "image/jpeg", "A march moment", None, "published",
                 datetime.now(timezone.utc))
            ])

    @contextmanager
    def fake_db():
        yield MediaConnection()

    monkeypatch.setattr(main, "db", fake_db)
    with TestClient(main.app) as client:
        response = client.get("/api/v1/media/feed")
    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["id"] == 7
    assert item["caption"] == "A march moment"
    assert "user_id" not in item
    assert "status" not in item


def test_supabase_auth_fails_closed_when_not_configured(monkeypatch):
    monkeypatch.setattr(main, "SUPABASE_URL", "")
    monkeypatch.setattr(main, "SUPABASE_ANON_KEY", "")
    with TestClient(main.app) as client:
        response = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer test-token"})
    assert response.status_code == 503


def test_supabase_auth_requires_bearer_token(monkeypatch):
    monkeypatch.setattr(main, "SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setattr(main, "SUPABASE_ANON_KEY", "public-test-key")
    with TestClient(main.app) as client:
        response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_field_updates_require_authenticated_role(monkeypatch):
    monkeypatch.setattr(main, "SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setattr(main, "SUPABASE_ANON_KEY", "public-test-key")
    with TestClient(main.app) as client:
        response = client.post("/api/v1/field/updates", json={
            "category": "community_visit", "lga": "Ibadan North",
            "message": "A field visit was completed successfully."
        })
    assert response.status_code == 401

def test_cors_preflight_allows_authenticated_march_updates():
    with TestClient(main.app) as client:
        response = client.options(
            "/api/v1/march/ops/checklist",
            headers={
                "Origin": "https://omode25-cell.github.io",
                "Access-Control-Request-Method": "PUT",
                "Access-Control-Request-Headers": "authorization,content-type",
            },
        )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "https://omode25-cell.github.io"
    assert "PUT" in response.headers.get("access-control-allow-methods", "")


def test_cors_preflight_allows_incident_status_updates():
    with TestClient(main.app) as client:
        response = client.options(
            "/api/v1/march/ops/incidents/1",
            headers={
                "Origin": "https://omode25-cell.github.io",
                "Access-Control-Request-Method": "PATCH",
                "Access-Control-Request-Headers": "authorization,content-type",
            },
        )
    assert response.status_code == 200
    assert "PATCH" in response.headers.get("access-control-allow-methods", "")


def test_media_feed_uses_older_id_cursor(monkeypatch):
    class CursorConnection:
        def execute(self, query, params=None):
            assert "id < %s" in query
            assert params == (12, 3)
            return FakeCursor([
                (11, "11111111-1111-4111-8111-111111111111", "user/a.jpg",
                 "photo", "image/jpeg", "Older one", None, "published",
                 datetime.now(timezone.utc)),
                (10, "11111111-1111-4111-8111-111111111111", "user/b.jpg",
                 "photo", "image/jpeg", "Older two", None, "published",
                 datetime.now(timezone.utc)),
                (9, "11111111-1111-4111-8111-111111111111", "user/c.jpg",
                 "photo", "image/jpeg", "Older three", None, "published",
                 datetime.now(timezone.utc)),
            ])

    @contextmanager
    def fake_db():
        yield CursorConnection()

    monkeypatch.setattr(main, "db", fake_db)
    with TestClient(main.app) as client:
        response = client.get("/api/v1/media/feed?limit=3&before_id=12")
    assert response.status_code == 200
    assert [x["id"] for x in response.json()["items"]] == [11, 10, 9]
    assert response.json()["next_cursor"] == 9


def test_delete_media_post_returns_storage_path_for_cleanup(monkeypatch):
    monkeypatch.setattr(
        main, "require_supabase_user",
        lambda authorization: {"id": "11111111-1111-4111-8111-111111111111"},
    )

    class DeleteConnection:
        def execute(self, query, params=None):
            assert "DELETE FROM media_posts" in query
            assert params == (77, "11111111-1111-4111-8111-111111111111")
            return FakeCursor(("11111111-1111-4111-8111-111111111111/photo.jpg",))

    @contextmanager
    def fake_db():
        yield DeleteConnection()

    monkeypatch.setattr(main, "db", fake_db)
    with TestClient(main.app) as client:
        response = client.delete(
            "/api/v1/media/posts/77",
            headers={"Authorization": "Bearer test-session"},
        )
    assert response.status_code == 200
    assert response.json() == {
        "deleted": True,
        "object_path": "11111111-1111-4111-8111-111111111111/photo.jpg",
    }


def test_delete_media_post_returns_not_found_for_non_owner(monkeypatch):
    monkeypatch.setattr(
        main, "require_supabase_user",
        lambda authorization: {"id": "11111111-1111-4111-8111-111111111111"},
    )

    class DeleteConnection:
        def execute(self, query, params=None):
            return FakeCursor(None)

    @contextmanager
    def fake_db():
        yield DeleteConnection()

    monkeypatch.setattr(main, "db", fake_db)
    with TestClient(main.app) as client:
        response = client.delete(
            "/api/v1/media/posts/77",
            headers={"Authorization": "Bearer test-session"},
        )
    assert response.status_code == 404
