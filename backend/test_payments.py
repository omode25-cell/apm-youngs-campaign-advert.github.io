import os

from fastapi.testclient import TestClient

import main


def test_payment_provider_registry_does_not_claim_unbuilt_adapters_are_live(monkeypatch):
    for key in (
        "PAYSTACK_SECRET_KEY", "FLUTTERWAVE_SECRET_KEY", "FLW_WEBHOOK_HASH",
        "MONNIFY_API_KEY", "INTERSWITCH_CLIENT_ID",
    ):
        monkeypatch.delenv(key, raising=False)
    with TestClient(main.app) as client:
        response = client.get("/api/v1/payments/providers")
    assert response.status_code == 200
    providers = response.json()["providers"]
    assert providers["paystack"]["checkout_api_enabled"] is False
    assert providers["flutterwave"]["checkout_api_enabled"] is False
    assert providers["monnify"]["adapter_status"] == "provider_profile_only_adapter_pending"
    assert providers["interswitch"]["adapter_status"] == "provider_profile_only_adapter_pending"


def test_payment_intent_fails_closed_without_provider_credentials(monkeypatch):
    monkeypatch.delenv("PAYSTACK_SECRET_KEY", raising=False)
    with TestClient(main.app) as client:
        response = client.post("/api/v1/payments/intents", json={
            "provider": "paystack",
            "email": "payer@example.org",
            "amount_minor": 250000,
            "purpose": "community contribution",
        })
    assert response.status_code == 503


def test_payment_intent_requires_idempotency_key(monkeypatch):
    monkeypatch.setenv("PAYSTACK_SECRET_KEY", "test-secret")
    monkeypatch.setenv("PAYMENT_CALLBACK_URL", "https://example.org/payment-return/")
    with TestClient(main.app) as client:
        response = client.post("/api/v1/payments/intents", json={
            "provider": "paystack",
            "email": "payer@example.org",
            "amount_minor": 250000,
            "purpose": "community contribution",
        })
    assert response.status_code == 400
    assert "Idempotency-Key" in response.json()["detail"]


def test_payment_intent_rejects_untrusted_callback(monkeypatch):
    monkeypatch.setenv("PAYSTACK_SECRET_KEY", "test-secret")
    monkeypatch.setenv("PAYMENT_CALLBACK_URL", "https://example.org/payment-return/")
    with TestClient(main.app) as client:
        response = client.post(
            "/api/v1/payments/intents",
            headers={"Idempotency-Key": "test-payment-request-0001"},
            json={
                "provider": "paystack",
                "email": "payer@example.org",
                "amount_minor": 250000,
                "purpose": "community contribution",
                "callback_url": "https://attacker.example/collect",
            },
        )
    assert response.status_code == 400
    assert "callback URL" in response.json()["detail"]


def test_paystack_webhook_rejects_invalid_signature(monkeypatch):
    monkeypatch.setenv("PAYSTACK_SECRET_KEY", "test-secret")
    with TestClient(main.app) as client:
        response = client.post(
            "/api/v1/payments/webhooks/paystack",
            content=b'{"event":"charge.success","data":{"reference":"IAC-12345678"}}',
            headers={"x-paystack-signature": "not-a-valid-signature"},
        )
    assert response.status_code == 401


def test_unknown_payment_webhook_provider_is_rejected():
    with TestClient(main.app) as client:
        response = client.post("/api/v1/payments/webhooks/unknown", content=b"{}")
    assert response.status_code == 404


def test_payment_status_fails_closed_without_database(monkeypatch):
    monkeypatch.setattr(main, "pool", None)
    with TestClient(main.app) as client:
        response = client.get("/api/v1/payments/intents/IAC-12345678")
    assert response.status_code == 503
