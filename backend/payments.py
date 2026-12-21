"""Payment integration layer for Nigerian payment providers.

Live transactions are disabled until provider credentials and merchant approvals exist.
The browser never receives secret keys. Payment status is confirmed server-to-server.
"""
import hashlib
import hmac
import json
import os
import uuid
from decimal import Decimal
from typing import Optional

import requests
from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, EmailStr, Field

router = APIRouter(prefix="/api/v1/payments", tags=["payments"])
TIMEOUT = (5, 20)
CURRENCY = "NGN"

PROVIDERS = {
    "paystack": {
        "name": "Paystack",
        "env": "PAYSTACK_SECRET_KEY",
        "checkout": True,
        "channels": ["card", "bank_transfer", "ussd", "bank"],
        "capabilities": ["hosted_checkout", "signed_webhooks", "server_side_transaction_verification"],
    },
    "flutterwave": {
        "name": "Flutterwave",
        "env": "FLUTTERWAVE_SECRET_KEY",
        "checkout": True,
        "channels": ["card", "bank_transfer", "ussd", "bank", "qr"],
        "capabilities": ["hosted_checkout", "signed_webhooks", "server_side_transaction_verification"],
    },
    "monnify": {
        "name": "Monnify",
        "env": "MONNIFY_API_KEY",
        "checkout": False,
        "channels": ["bank_transfer", "virtual_account"],
        "capabilities": ["planned_virtual_accounts", "planned_transaction_verification", "planned_webhook_verification"],
    },
    "interswitch": {
        "name": "Interswitch",
        "env": "INTERSWITCH_CLIENT_ID",
        "checkout": False,
        "channels": ["card", "bank_transfer", "ussd"],
        "capabilities": ["planned_checkout", "planned_transaction_verification", "planned_webhook_verification"],
    },
}

class PaymentIntentIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    provider: str = Field(pattern="^(paystack|flutterwave)$")
    email: EmailStr
    amount_minor: int = Field(gt=0, le=100_000_000)
    purpose: str = Field(min_length=3, max_length=80)
    reference: Optional[str] = Field(default=None, min_length=8, max_length=100)
    callback_url: Optional[str] = Field(default=None, max_length=500)

def provider_readiness():
    result = {}
    for key, item in PROVIDERS.items():
        credential_present = bool(os.getenv(item["env"], "").strip())
        extra_present = True
        if key == "flutterwave":
            extra_present = bool(os.getenv("FLW_WEBHOOK_HASH", "").strip())
        if key == "paystack":
            extra_present = bool(os.getenv("PAYSTACK_SECRET_KEY", "").strip())
        result[key] = {
            "name": item["name"],
            "configured": bool(item["checkout"] and credential_present and extra_present),
            "adapter_status": "checkout_api_ready_credentials_required" if item["checkout"] else "provider_profile_only_adapter_pending",
            "merchant_activation_required": True,
            "checkout_api_enabled": bool(item["checkout"] and credential_present and extra_present),
            "channels": item["channels"],
            "capabilities": item["capabilities"],
            "mode": os.getenv("PAYMENT_MODE", "test").lower(),
        }
    return result

@router.get("/providers")
def list_payment_providers():
    return {"currency": CURRENCY, "providers": provider_readiness(),
            "notice": "Provider availability depends on merchant approval, account configuration and enabled payment channels."}

@router.post("/intents", status_code=201)
def create_payment_intent(payload: PaymentIntentIn, request: Request,
                           idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key")):
    providers = provider_readiness()
    if not providers[payload.provider]["configured"]:
        raise HTTPException(status_code=503, detail=f"{payload.provider.title()} is not configured for live checkout. Add its server-side credentials and webhook secret.")
    if not idempotency_key or len(idempotency_key) < 12 or len(idempotency_key) > 128:
        raise HTTPException(status_code=400, detail="A unique Idempotency-Key header (12–128 characters) is required.")
    callback_url = os.getenv("PAYMENT_CALLBACK_URL", "").strip()
    if not callback_url:
        raise HTTPException(status_code=503, detail="The trusted payment return URL is not configured.")
    if payload.callback_url and payload.callback_url.rstrip("/") != callback_url.rstrip("/"):
        raise HTTPException(status_code=400, detail="The callback URL must match the configured project return URL.")
    try:
        with request.app.state.payment_db() as conn:
            existing = conn.execute("""SELECT reference,provider,amount_minor,currency,status,checkout_url,email,purpose
                FROM payment_transactions WHERE idempotency_key=%s""", (idempotency_key,)).fetchone()
        if existing:
            if (existing[1] != payload.provider or int(existing[2]) != payload.amount_minor
                    or existing[6] != str(payload.email).lower() or existing[7] != payload.purpose
                    or (payload.reference and existing[0] != payload.reference)):
                raise HTTPException(status_code=409, detail="This Idempotency-Key was already used for a different payment.")
            return {"provider": existing[1], "reference": existing[0], "amount_minor": existing[2],
                    "currency": existing[3], "status": existing[4], "checkout_url": existing[5],
                    "idempotent_replay": True}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Payment database is not available.") from exc
    reference = payload.reference or ("IAC-" + uuid.uuid4().hex.upper())
    amount = Decimal(payload.amount_minor) / Decimal(100)
    try:
        if payload.provider == "paystack":
            secret = os.environ["PAYSTACK_SECRET_KEY"]
            response = requests.post("https://api.paystack.co/transaction/initialize",
                headers={"Authorization": "Bearer " + secret, "Content-Type": "application/json"},
                json={"email": str(payload.email), "amount": payload.amount_minor, "currency": CURRENCY,
                      "reference": reference, "callback_url": callback_url,
                      "metadata": {"purpose": payload.purpose, "idempotency_key": idempotency_key}},
                timeout=TIMEOUT)
            data = response.json()
            if response.status_code >= 300 or not data.get("status"):
                raise HTTPException(status_code=502, detail="Paystack could not initialise this payment.")
            checkout_url = data["data"]["authorization_url"]
            with request.app.state.payment_db() as conn:
                conn.execute("""INSERT INTO payment_transactions
                    (reference,provider,email,amount_minor,currency,purpose,status,checkout_url,idempotency_key)
                    VALUES (%s,%s,%s,%s,%s,%s,'pending',%s,%s)
                    ON CONFLICT (idempotency_key) DO NOTHING""",
                    (reference, payload.provider, str(payload.email).lower(), payload.amount_minor,
                     CURRENCY, payload.purpose, checkout_url, idempotency_key))
            return {"provider": "paystack", "reference": reference, "checkout_url": checkout_url,
                    "access_code": data["data"].get("access_code"), "status": "pending", "currency": CURRENCY,
                    "amount_minor": payload.amount_minor}
        secret = os.environ["FLUTTERWAVE_SECRET_KEY"]
        response = requests.post("https://api.flutterwave.com/v3/payments",
            headers={"Authorization": "Bearer " + secret, "Content-Type": "application/json"},
            json={"tx_ref": reference, "amount": f"{amount:.2f}", "currency": CURRENCY,
                  "redirect_url": callback_url,
                  "customer": {"email": str(payload.email)},
                  "meta": {"purpose": payload.purpose, "idempotency_key": idempotency_key}},
            timeout=TIMEOUT)
        data = response.json()
        if response.status_code >= 300 or data.get("status") != "success":
            raise HTTPException(status_code=502, detail="Flutterwave could not initialise this payment.")
        checkout_url = data["data"]["link"]
        with request.app.state.payment_db() as conn:
            conn.execute("""INSERT INTO payment_transactions
                (reference,provider,email,amount_minor,currency,purpose,status,checkout_url,idempotency_key)
                VALUES (%s,%s,%s,%s,%s,%s,'pending',%s,%s)
                ON CONFLICT (idempotency_key) DO NOTHING""",
                (reference, payload.provider, str(payload.email).lower(), payload.amount_minor,
                 CURRENCY, payload.purpose, checkout_url, idempotency_key))
        return {"provider": "flutterwave", "reference": reference, "checkout_url": checkout_url,
                "status": "pending", "currency": CURRENCY, "amount_minor": payload.amount_minor}
    except HTTPException:
        raise
    except (requests.RequestException, ValueError, KeyError) as exc:
        raise HTTPException(status_code=502, detail="Payment provider is temporarily unavailable.") from exc

@router.post("/webhooks/{provider}")
async def payment_webhook(provider: str, request: Request,
                          x_paystack_signature: Optional[str] = Header(default=None),
                          verif_hash: Optional[str] = Header(default=None, alias="verif-hash")):
    if provider not in {"paystack", "flutterwave"}:
        raise HTTPException(status_code=404, detail="Webhook provider is not enabled.")
    raw = await request.body()
    if provider == "paystack":
        secret = os.getenv("PAYSTACK_SECRET_KEY", "")
        expected = hmac.new(secret.encode(), raw, hashlib.sha512).hexdigest() if secret else ""
        if not expected or not x_paystack_signature or not hmac.compare_digest(expected, x_paystack_signature):
            raise HTTPException(status_code=401, detail="Invalid Paystack webhook signature.")
    else:
        secret = os.getenv("FLW_WEBHOOK_HASH", "")
        if not secret or not verif_hash or not hmac.compare_digest(secret, verif_hash):
            raise HTTPException(status_code=401, detail="Invalid Flutterwave webhook signature.")
    try:
        event = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=400, detail="Invalid webhook payload.") from exc
    data = event.get("data") or {}
    reference = data.get("reference") or data.get("tx_ref")
    if provider == "paystack" and event.get("event") != "charge.success":
        return {"received": True, "ignored": True}
    if provider == "flutterwave" and event.get("event") != "charge.completed":
        return {"received": True, "ignored": True}
    if not reference:
        raise HTTPException(status_code=400, detail="Webhook is missing a payment reference.")
    try:
        with request.app.state.payment_db() as conn:
            row = conn.execute("""SELECT amount_minor,currency,status FROM payment_transactions
                WHERE reference=%s AND provider=%s""", (reference, provider)).fetchone()
        if not row:
            return {"received": True, "matched": False}
        if row[2] == "succeeded":
            return {"received": True, "duplicate": True, "reference": reference}
        if row[2] != "pending":
            return {"received": True, "ignored": True, "reference": reference, "status": row[2]}
        if provider == "paystack":
            secret = os.environ["PAYSTACK_SECRET_KEY"]
            verified_response = requests.get("https://api.paystack.co/transaction/verify/" + reference,
                headers={"Authorization": "Bearer " + secret}, timeout=TIMEOUT)
            verified = verified_response.json()
            vdata = verified.get("data") or {}
            valid = (verified_response.ok and verified.get("status") and vdata.get("status") == "success"
                     and int(vdata.get("amount", -1)) == int(row[0]) and vdata.get("currency") == row[1]
                     and vdata.get("reference") == reference)
        else:
            transaction_id = data.get("id")
            if not transaction_id:
                raise HTTPException(status_code=400, detail="Flutterwave webhook is missing transaction ID.")
            secret = os.environ["FLUTTERWAVE_SECRET_KEY"]
            verified_response = requests.get("https://api.flutterwave.com/v3/transactions/" + str(transaction_id) + "/verify",
                headers={"Authorization": "Bearer " + secret}, timeout=TIMEOUT)
            verified = verified_response.json()
            vdata = verified.get("data") or {}
            valid = (verified_response.ok and verified.get("status") == "success" and vdata.get("status") == "successful"
                     and int((Decimal(str(vdata.get("amount", "0"))) * 100).quantize(Decimal("1"))) == int(row[0])
                     and vdata.get("currency") == row[1] and vdata.get("tx_ref") == reference)
        if not valid:
            return {"received": True, "verified": False, "reference": reference}
        with request.app.state.payment_db() as conn:
            conn.execute("""UPDATE payment_transactions SET status='succeeded',
                provider_transaction_id=%s,verified_at=NOW(),updated_at=NOW()
                WHERE reference=%s AND status='pending'""",
                (str(vdata.get("id") or ""), reference))
            conn.execute("""INSERT INTO payment_ledger_entries
                (reference,account_code,entry_type,amount_minor,currency)
                VALUES (%s,'provider_clearing','debit',%s,%s),
                       (%s,'unallocated_funds','credit',%s,%s)
                ON CONFLICT DO NOTHING""",
                (reference, int(row[0]), row[1], reference, int(row[0]), row[1]))
        return {"received": True, "verified": True, "reference": reference, "status": "succeeded"}
    except HTTPException:
        raise
    except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=503, detail="Payment verification is temporarily unavailable.") from exc

@router.get("/intents/{reference}")
def get_payment_intent(reference: str, request: Request):
    try:
        with request.app.state.payment_db() as conn:
            row = conn.execute("""SELECT provider,amount_minor,currency,purpose,status,created_at,verified_at
                FROM payment_transactions WHERE reference=%s""", (reference,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Payment reference was not found.")
        return {"reference": reference, "provider": row[0], "amount_minor": row[1],
                "currency": row[2], "purpose": row[3], "status": row[4],
                "created_at": row[5].isoformat() if row[5] else None,
                "verified_at": row[6].isoformat() if row[6] else None}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Payment status is temporarily unavailable.") from exc
