# Nigerian payment integrations

## Current implementation

The backend exposes a normalized payment API under `/api/v1/payments`.

- `GET /api/v1/payments/providers` — reports provider configuration state and supported channels.
- `POST /api/v1/payments/intents` — starts hosted NGN checkout with Paystack or Flutterwave.
- `POST /api/v1/payments/webhooks/paystack` — validates Paystack's HMAC-SHA512 signature, then verifies the transaction directly with Paystack.
- `POST /api/v1/payments/webhooks/flutterwave` — validates the configured Flutterwave webhook hash, then verifies the transaction directly with Flutterwave.
- `GET /api/v1/payments/intents/{reference}` — returns the server-side transaction status for the return page.

Payment intent request:

```json
{
  "provider": "paystack",
  "email": "payer@example.com",
  "amount_minor": 500000,
  "purpose": "community contribution",
  "callback_url": "https://YOUR_DOMAIN/payment-return/"
}
```

Send a unique `Idempotency-Key` header of 12–128 characters. Amounts are NGN kobo (₦5,000.00 = 500000). Never put provider secret keys in frontend code.

## Cloud environment variables

Configure these as encrypted secrets in the backend hosting environment:

- `PAYMENT_MODE=test` until sandbox validation is complete.
- `PAYMENT_CALLBACK_URL=https://YOUR_DOMAIN/payment-return/`
- `PAYSTACK_SECRET_KEY`
- `FLUTTERWAVE_SECRET_KEY`
- `FLW_WEBHOOK_HASH`
- `MONNIFY_API_KEY`, `MONNIFY_SECRET_KEY`, `MONNIFY_CONTRACT_CODE`
- `INTERSWITCH_CLIENT_ID`, `INTERSWITCH_CLIENT_SECRET`, `INTERSWITCH_ENVIRONMENT`

The provider readiness response distinguishes implemented hosted-checkout integrations from provider profiles whose adapters are still pending. Monnify and Interswitch are not live checkout integrations in this release.

## Before accepting real money

1. Complete merchant onboarding, KYC and provider production approval.
2. Configure production credentials and webhook URLs in the provider dashboards.
3. Validate successful, failed, abandoned, duplicate, delayed and reversed payments in sandbox.
4. Reconcile provider settlement reports against the payment ledger.
5. Have an authorised finance operator approve refunds and payouts.
6. Obtain legal/compliance review before holding customer balances, operating stored-value wallets or issuing withdrawals. A ledger table does not itself confer regulatory authorisation.

This release does not yet implement virtual-account issuance, wallet withdrawals, transfers/payouts, automated refunds or full settlement reconciliation. Do not represent these as active features until their adapters, controls and provider approvals are completed.
