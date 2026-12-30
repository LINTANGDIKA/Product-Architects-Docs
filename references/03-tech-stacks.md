# Phase 3 & 4 Reference: Tech Stack Selection & Blueprint Contract

## Phase 3: Curated Stack Packages

Ask the user for their preferred Frontend, Backend, Database, and target scale.
If the user is unsure, present these 3 packages clearly:

| Tier | Frontend | Backend | Database | Best Fit |
| :--- | :--- | :--- | :--- | :--- |
| **1. Fast MVP** | Next.js (TypeScript) or React (Vite + TS) | Next.js API Routes / Hono / Express (TS) | PostgreSQL (or SQLite for local demo) | Rapid prototyping, solo/small team, single language across FE & BE |
| **2. Modern Scalable** | React + TypeScript (Vite + TanStack Query) or Vue/Nuxt | NestJS (TS), FastAPI (Python), or Go (Gin/Fiber) | PostgreSQL + Redis (optional cache/queue) | Clean FE/BE separation, high throughput, growing product teams |
| **3. Enterprise Standard** | Angular (TS) or React + TypeScript | C# (.NET / ASP.NET Core), Java (Spring Boot), or NestJS (TS) | PostgreSQL, SQL Server, or Oracle | Banks, multifinance, corporations; strict typing, LTS support, RBAC/SSO, auditability |

### What Makes a Stack "Enterprise-Ready"
When the user picks Enterprise Standard, enforce:
- Strict static typing across FE, BE, and API DTOs/schemas
- Layered / Clean / Modular architecture (Controller -> Service -> Repository)
- Migration-driven database schema (never ad-hoc manual table edits)
- RBAC authorization middleware + centralized exception handling + audit trail
- Environment-based configuration (`.env` / `appsettings`) with startup validation
- For local PHP/Laravel stacks using XAMPP MariaDB, document clean shutdown
  hygiene in `README.md` and use [08-local-db-recovery.md](./08-local-db-recovery.md)
  only on demand if MariaDB fails to start.

---

## Phase 4: Blueprint & Contract Alignment (Before Mass Coding)

Produce a concise blueprint and confirm before scaffolding full code:

1. **Repository & Folder Structure:**
   - Clear separation between `frontend/` and `backend/` (plus `docs/`).
   - Dedicated modules for `auth`, `middleware` (rate limit, error handler,
     request logger), `validators`, `services`, `repositories/db`.
2. **Database Schema & Index Plan:**
   - Tables, primary keys (prefer UUID/ULID for exposed resource IDs), foreign
     keys, unique constraints (for idempotency/deduplication), and **explicit
     indexes** on every `WHERE`, `JOIN`, `ORDER BY`, and FK column.
3. **API Contract Summary:**
   - Method, path, required role/auth, request schema, paginated/standard
     response envelope, and standard error response envelope:
     ```json
     {
       "success": false,
       "error": {
         "code": "PAYMENT_PROCESSING_FAILED",
         "message": "Unable to process your payment right now. Please try again.",
         "referenceId": "ERR-9F2A4C1B"
       }
     }
     ```
