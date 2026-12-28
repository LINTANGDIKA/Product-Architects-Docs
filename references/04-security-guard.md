# Engineering Guard: Security (Secure-by-Design & Audit)

Modern attackers use automated AI agents to probe applications for IDOR,
injection, weak auth, brute-force, and leaked secrets. Enforce every rule below
during Phase 5 (Build) and verify during Phase 6 (Verification Gate).

## 1. Authentication & Authorization (Anti-IDOR)
- **Server-Side Enforcement Only:** Never rely on hiding UI buttons or passing
  `role` / `userId` from the client body. Always derive identity from verified
  server session/JWT claims.
- **Object-Level Ownership Checks:** On every `GET/PUT/PATCH/DELETE` by ID,
  verify that the authenticated user owns the resource OR holds an explicit
  privileged role.
- **Password & Token Hygiene:** Hash passwords with Argon2id or bcrypt (cost >=
  12). Store session tokens in `HttpOnly`, `Secure`, `SameSite=Lax/Strict`
  cookies when using browsers; keep access tokens short-lived.

## 2. Strict Input Validation & Anti-Injection
- **Schema Validation on Every Endpoint:** Validate body, query params, and URL
  params using strict schemas (Zod, Pydantic, FluentValidation, Bean Validation)
  with explicit types, max lengths, and allow-lists.
- **Parameterized Queries Only:** Strictly forbid string concatenation or
  interpolation in SQL/NoSQL queries. Use parameterized queries or typed ORM
  methods.
- **XSS, CSRF & Upload Defense:**
  - Escape untrusted text; forbid unsafe `dangerouslySetInnerHTML` / raw `v-html`
    / `innerHTML` unless passed through a vetted sanitizer.
  - Validate file uploads by allow-listed extension, MIME/magic bytes, and max
    file size; rename files with random UUIDs and store outside executable web
    roots.

## 3. Rate Limiting & Anti-Abuse
- Apply rate limiting to all sensitive and high-cost endpoints:
  - Auth endpoints (`login`, `register`, `forgot-password`, `otp`) — strict limit
    (e.g., 5-10 req/min per IP + account lockout/backoff).
  - Public write, search, export, and upload endpoints — bounded rate limits.
- Set strict HTTP request body size limits (e.g., `1mb` JSON default) and
  outbound HTTP timeouts.

## 4. Secrets, Headers, CORS & Dependencies
- **Zero Hardcoded Secrets:** Never commit API keys, DB passwords, JWT secrets,
  or private keys. Load from environment variables and document placeholders in
  `.env.example`.
- **Tight CORS & Security Headers:** Never use `Access-Control-Allow-Origin: *`
  together with credentials. Configure standard security headers (`CSP`,
  `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `HSTS` in prod).
- **Safe Error Exposure:** Never return raw SQL errors, file paths, or stack
  traces in HTTP responses. Return only a user-friendly message + `referenceId`.
- **Dependency Hygiene:** Pin or lock dependency versions and run `npm audit` /
  `pip-audit` during Phase 6.

## 5. Verification Checklist (Record in Dev Docs)
During Phase 6, record pass/warn/fail status for:
- [ ] Server-side auth & ownership (anti-IDOR) checks present on protected routes
- [ ] Input schema validation on all write/query endpoints
- [ ] Zero raw string-interpolated queries
- [ ] Rate limiting configured on auth & sensitive routes
- [ ] Zero hardcoded secrets in codebase
- [ ] Log redaction active for passwords, tokens, API keys, PII
- [ ] Error handler masks internals from API responses
- [ ] Dependency vulnerability audit executed
