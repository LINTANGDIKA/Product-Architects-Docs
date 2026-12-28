# Engineering Guard: Structured Logging & Safe Error Handling

Every generated backend and frontend must maintain a strict separation between
**developer diagnostics (detailed structured logs)** and **user-facing messages
(clear, actionable, non-technical notifications)**.

## 1. Correlation ID / Error Reference ID (Mandatory Bridge)
- Generate a unique `requestId` / `correlationId` for every incoming HTTP
  request (or accept `X-Request-Id` if sanitized).
- When an error occurs:
  - **Backend Log:** Writes full diagnostic detail tagged with the
    `referenceId` (e.g., `ERR-7C4A91E2`).
  - **HTTP Response & Frontend UI:** Displays a calm, user-friendly message
    explaining what happened / what to try next, plus the `referenceId`
    (e.g., *"Data gagal disimpan. Silakan coba lagi beberapa saat. Kode referensi: ERR-7C4A91E2"*).
  - Support/developers can search `ERR-7C4A91E2` in server logs to locate the
    exact stack trace and execution context immediately.

## 2. Structured JSON Logging & Log Levels
Use structured JSON logs (never scattered ad-hoc `console.log("here 1")`) with
consistent fields:
```json
{
  "timestamp": "2026-12-28T11:15:02.120Z",
  "level": "ERROR",
  "service": "orders-api",
  "requestId": "req-41a9c0",
  "referenceId": "ERR-7C4A91E2",
  "action": "order.create",
  "actorId": "usr_9182",
  "durationMs": 42,
  "errorCode": "INSUFFICIENT_STOCK",
  "message": "Failed to reserve inventory during checkout",
  "stack": "..."
}
```

Use log levels intentionally (avoid noisy logging on every line of code):
- `INFO`: Important business/lifecycle events (startup, login success, record
  created/approved, external integration completed) with latency (`durationMs`).
- `WARN`: Recoverable anomalies (validation failure spikes, rate-limit hits,
  external API retry, deprecated usage).
- `ERROR`: Unexpected exceptions, DB failures, integration failures — MUST
  include `referenceId`, `action`, sanitized input metadata, and stack trace.
- `DEBUG`: Fine-grained execution details — disabled in production by default.

## 3. Mandatory Log Sanitization / Redaction
Create a centralized redaction helper in the logger so sensitive fields are
NEVER written to logs in plain text:
- Redact keys matching (case-insensitive): `password`, `pass`, `secret`,
  `token`, `authorization`, `cookie`, `apikey`, `api_key`, `otp`, `pin`,
  `creditcard`, `cardnumber`, `cvv`, `nik`, `ssn`.
- Replace values with `"[REDACTED]"` before serialization.

## 4. Centralized Error Middleware & Frontend Handling
- **Backend:** Catch all errors in one global error middleware:
  - Map known domain/validation errors (`AppError`) to proper HTTP `4xx` codes
    with clear user-safe messages.
  - Map unknown/unexpected errors to HTTP `500` with a generic safe message +
    `referenceId`, while logging full detail at `ERROR` level.
- **Frontend:**
  - Centralize API error parsing so every failed request shows a clean toast or
    inline alert with the user-friendly message and copyable `referenceId`
    (never `Uncaught TypeError` or raw JSON dumps).
  - Include a React/Vue/Angular Error Boundary for unexpected render crashes.
