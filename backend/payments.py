"""Payment integration layer for Nigerian payment providers.

Live transactions are disabled until provider credentials and merchant approvals exist.
The browser never receives secret keys. Payment status is confirmed server-to-server.
"""
import hashlib
import hmac
import json
import os
import uuid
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
        "capabilities": ["checkout", "webhook_verification", "transaction_verification", "refund_api", "transfer_api", "dedicated_virtual_accounts"],
    },
    "flutterwave": {
        "name": "Flutterwave",
        "env": "FLUTTERWAVE_SECRET_KEY",
        "checkout": True,
        "channels": ["card", "bank_transfer", "ussd", "bank", "qr"],
        "capabilities": ["checkout", "webhook_verification", "transaction_verification", "refund_api", "payout_api", "virtual_accounts"],
    },
    "monnify": {
        "name": "Monnify",
        "env": "MONNIFY_API_KEY",
        "checkout": False,
        "channels": ["bank_transfer", "virtual_account"],
        "capabilities": ["reserved_virtual_accounts", "transaction_verification", "webhook_verification", "disbursements"],
    },
    "interswitch": {
        "name": "Interswitch",
        "env": "INTERSWITCH_CLIENT_ID",
        "checkout": False,
        "channels": ["card", "bank_transfer", "ussd"],
        "capabilities": ["checkout", "transaction_verification", "webhook_verification", "refund_api"],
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
            "configured": credential_present and extra_present,
            "merchant_activation_required": True,
            "checkout_api_enabled": bool(item["checkout"] and credential_present),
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
    reference = payload.reference or ("IAC-" + uuid.uuid4().hex.upper())
    amount = payload.amount_minor / 100
    try:
        if payload.provider == "paystack":
            secret = os.environ["PAYSTACK_SECRET_KEY"]
            response = requests.post("https://api.paystack.co/transaction/initialize",
                headers={"Authorization": "Bearer " + secret, "Content-Type": "application/json"},
                json={"email": str(payload.email), "amount": payload.amount_minor, "currency": CURRENCY,
                      "reference": reference, "callback_url": payload.callback_url,
                      "metadata": {"purpose": payload.purpose, "idempotency_key": idempotency_key}},
                timeout=TIMEOUT)
            data = response.json()
            if response.status_code >= 300 or not data.get("status"):
                raise HTTPException(status_code=502, detail="Paystack could not initialise this payment.")
            return {"provider": "paystack", "reference": reference, "checkout_url": data["data"]["authorization_url"],
                    "access_code": data["data"].get("access_code"), "status": "pending", "currency": CURRENCY,
                    "amount_minor": payload.amount_minor}
        secret = os.environ["FLUTTERWAVE_SECRET_KEY"]
        response = requests.post("https://api.flutterwave.com/v3/payments",
            headers={"Authorization": "Bearer " + secret, "Content-Type": "application/json"},
            json={"tx_ref": reference, "amount": f"{amount:.2f}", "currency": CURRENCY,
                  "redirect_url": payload.callback_url or os.getenv("PAYMENT_CALLBACK_URL", ""),
                  "customer": {"email": str(payload.email)},
                  "meta": {"purpose": payload.purpose, "idempotency_key": idempotency_key}},
            timeout=TIMEOUT)
        data = response.json()
        if response.status_code >= 300 or data.get("status") != "success":
            raise HTTPException(status_code=502, detail="Flutterwave could not initialise this payment.")
        return {"provider": "flutterwave", "reference": reference, "checkout_url": data["data"]["link"],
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
    # Webhook authenticity alone does not credit an account. Verify the transaction
    # directly with the provider and reconcile amount/currency/reference in the ledger.
    reference = (event.get("data") or {}).get("reference") or (event.get("data") or {}).get("tx_ref")
    return {"received": True, "provider": provider, "reference": reference,
            "verification_required": True,
            "message": "Webhook signature accepted. Confirm the transaction through the provider verification API before crediting any balance."}
