---
name: product-architect-docs
description: >-
  End-to-end AI product engineering and handover documentation workflow. Use when
  the user wants to build a new application or product from either an uploaded
  BRD/requirements document or a free-form idea, with strict human-in-the-loop
  approval gates (Zero-Assumption BRD Audit, Anti-AI-Slop UI design, MVP/Scalable/Enterprise
  stack selection, Blueprint contract, Secure-by-Design & Performance-by-Design
  coding with structured logging and correlation IDs, verification gate) followed
  by automatic generation of a User Guide PowerPoint (.pptx) and a bilingual
  (ID/EN), dark/light interactive Developer Documentation (.html) with accurate
  file line numbers and a Bug/Risk Radar. Also use when syncing/updating
  handover docs for an existing codebase.
---

# Product Architect & Handover Docs Workflow

This skill enforces a strict, gated software delivery pipeline so the agent
never invents undocumented requirements, never ships insecure or sluggish code,
and always produces accurate, verified handover documentation for both
non-technical users (`.pptx`) and developers (`.html`).

## Two Entry Modes

- **Mode A — New Product (Full Pipeline):** Execute Phases 1 through 7 in order.
  **NEVER skip a `STOP GATE`.** Wait for explicit user confirmation before
  advancing past any gate.
- **Mode B — Sync / Update Docs (Existing Project):** When the user asks to
  refresh documentation after code changes, jump directly to **Phase 6
  (Verification Gate)** and **Phase 7 (Auto-Generate Docs)**.

---

## Mandatory Security Rules for Skill Scripts (NON-NEGOTIABLE)

Whenever running or maintaining scripts in `./scripts/`:
1. **Strict Pinned Dependencies Only:** Always run Python scripts using the exact
   pinned versions in [requirements.txt](./scripts/requirements.txt). Never
   auto-upgrade packages or install unpinned `@latest` dependencies without
   explicitly auditing CVEs first.
2. **100% Read-Only Scanner:** `scan_codebase.py` must ONLY read files and
   inspect text/line numbers. It must NEVER execute project code, import project
   modules, or use `eval()` / `exec()`.
3. **Strict HTML Escaping (Anti-XSS):** `build_dev_docs.py` must escape every
   code snippet, file path, and text string (`html.escape` + safe JSON embedding
   + `textContent` DOM rendering) so repository contents can never trigger XSS
   when `dev-docs.html` is opened in a browser.

---

## Workflow Phases & Hard Stop Gates

### Phase 1 — Discovery & Requirements (Two Paths)
Ask the user which intake path they want:
- **Path A (Upload BRD / Spec Document):** Read [01-brd-audit.md](./references/01-brd-audit.md).
  Audit the document under the **Zero-Assumption Rule**. List every
  contradiction, ambiguity, missing edge case, integration gap, or permission
  gap categorized into **Blocker (Must Answer)** vs **Minor (Recommended Default)**.
- **Path B (Free-Form Product Idea):** Read [01-brd-audit.md](./references/01-brd-audit.md).
  Research domain patterns and user needs, draft a structured BRD separating
  **Core MVP Features** vs **Optional / Phase-2 Features**.

> **STOP GATE 1:** Do NOT proceed to Phase 2 until the user answers all Blocker
> questions (Path A) or selects the exact features to build (Path B). Lock the
> approved decisions into `docs/brd-clarified.md`.

### Phase 2 — Design & Anti-AI-Slop UI
Read [02-design-antislop.md](./references/02-design-antislop.md).
- Ask targeted design preference questions (audience vibe, brand color/tone,
  light/dark default, layout density, visual references).
- Check whether `impeccable` (`https://github.com/pbakaus/impeccable` — best for
  apps/dashboards) and/or `hallmark` (`https://github.com/Nutlope/hallmark` —
  best for landing/public web) are installed. If the recommended anti-slop skill
  is missing, show its official GitHub source + install command and offer to
  install it (with explicit user confirmation) or use the built-in rubric.
- Follow the Smart Routing rules in `02-design-antislop.md` so combined skills
  complement each other without style clashes.
- Present a concise Design Brief (visual direction, typography, palette tokens,
  key screen layouts, error/empty/loading states).

> **STOP GATE 2:** Do NOT proceed to Phase 3 until the user approves the design
> direction.

### Phase 3 — Tech Stack & Scale Selection
Read [03-tech-stacks.md](./references/03-tech-stacks.md).
- Ask about target scale (**Fast MVP**, **Modern Scalable**, or **Enterprise Standard**),
  preferred Frontend & Backend frameworks, Database, and Auth/RBAC needs.
- Offer 3 curated stack packages with trade-offs if the user is unsure.

> **STOP GATE 3:** Do NOT write application code until the user confirms the
> Frontend, Backend, and Database stack.

### Phase 4 — Blueprint & Contract Alignment
Using [03-tech-stacks.md](./references/03-tech-stacks.md), present a compact
blueprint before scaffolding:
- Folder structure for Frontend and Backend
- Database schema / ERD (including required indexes)
- API contracts (endpoints, auth roles, request/response shapes, error format)

> **STOP GATE 4:** Confirm the blueprint (quick user approval) before mass code
> generation.

### Phase 5 — Build Application (Secure, Fast, Observable)
For brand-new projects (Mode A), initialize a local Git repository (`git init` +
sensible `.gitignore` excluding `.env`, `node_modules`, `vendor`, `storage`,
build outputs) before writing application code so changes have clean version
history.

If a local XAMPP / MariaDB instance fails to start during PHP/Laravel
development, load and strictly follow
[08-local-db-recovery.md](./references/08-local-db-recovery.md) (read-only log
diagnosis, explicit user approval, verified backup, MOVE-only Aria log
quarantine; NEVER touch `ibdata1`/`ib_logfile*`).

Before writing code, read and enforce ALL three engineering guards:
1. [04-security-guard.md](./references/04-security-guard.md) — OWASP Top 10,
   server-side authorization/anti-IDOR, strict schema validation, parameterized
   queries, rate limiting, safe headers/CORS, zero hardcoded secrets.
2. [05-performance-guard.md](./references/05-performance-guard.md) — Fast Load
   (mandatory pagination, anti-N+1, projection, DB indexes, debounce/cache) and
   Safe Post (anti-double-submit/idempotency, ACID transactions, async heavy
   jobs, batch writes, timeouts).
3. [06-logging-errors.md](./references/06-logging-errors.md) — Structured JSON
   logging with log levels (`DEBUG`/`INFO`/`WARN`/`ERROR`), **Correlation /
   Error Reference ID** linking user-friendly UI error notifications to full
   developer server logs, and strict **PII/secret log redaction**.

### Phase 6 — Verification Gate (Mandatory Before Docs)
Do NOT generate final handover docs until the built codebase passes checks:
1. Run build / typecheck / lint and core automated tests (including error
   handling & auth checks). Fix failures first.
2. Run the read-only codebase scanner:
   ```bash
   python "<skill_dir>/scripts/scan_codebase.py" --root "<project_root>" --out "<project_root>/docs/.scan-report.json"
   ```
3. Run dependency audit if applicable (`npm audit` / `pip-audit`).
4. Review scanner findings (exact line numbers + static security/performance/bug
   risks). Fix any critical vulnerabilities immediately; document residual
   watch-items transparently in the Bug & Risk Radar.

### Phase 7 — Auto-Generate Handover Documentation
Read [07-docs-schema.md](./references/07-docs-schema.md).
1. **Ask Dev Docs Code-Explanation Mode (Quick Choice — Token Control):**
   Before writing `docs/.docs-manifest.json`, ask the user which explanation
   depth they want for `dev-docs.html` (default to **Option A** if the user
   asks to proceed without specifying):
   - **Option A — Flow Logic Bundle (`explanationMode: "flow"`, Recommended / Hemat Token):**
     Displays the real source code block FIRST (automatically sliced from disk
     by `build_dev_docs.py` using `lines` — DO NOT waste tokens copy-pasting
     source code into JSON), followed immediately by a concise explanation of
     the logic flow (`note` + optional `flowSteps`).
   - **Option B — Line-by-Line (`explanationMode: "line-by-line"`, Detail / Token Lebih Banyak):**
     For key files, adds `lineNotes` explaining individual lines alongside the
     real source code. Warn the user upfront that this consumes significantly
     more AI tokens.
2. Synthesize `<project_root>/docs/.docs-manifest.json` by combining:
   - Actual scanned files & **exact line numbers** from `.scan-report.json`
     (NEVER invent or guess line numbers).
   - `devDocs.authoredFiles`: exact list of files created or edited by the AI
     so the Folder Tree defaults cleanly to AI-touched project files PLUS all
     files cross-referenced by Journeys, Risks, APIs, Audits, or Architecture
     (guaranteeing zero dead links while hiding untouched framework boilerplate
     behind the "Semua File" toggle).
   - `devDocs.demoAccounts`: whenever seeder/example login accounts exist,
     include them with roles, email/username, dev password, test scenario, and
     a clear non-production notice.
   - Approved BRD & Clarification Decisions (`docs/brd-clarified.md`).
   - Verification results (Security Audit, Performance Audit, Bug & Risk Radar,
     Interactive Request Journeys, Logging/Error Reference).
   - Full bilingual content (`id` = Bahasa Indonesia, `en` = English).
3. Generate the **User Guide PowerPoint** (`<project_root>/docs/user-guide.pptx`,
   Swiss Editorial anti-slop deck with real screenshots, role boundaries,
   governance & release scope for both end-users and executive stakeholders):
   ```bash
   uv run --with-requirements "<skill_dir>/scripts/requirements.txt" python "<skill_dir>/scripts/build_user_ppt.py" --root "<project_root>" --manifest "<project_root>/docs/.docs-manifest.json" --out "<project_root>/docs/user-guide.pptx"
   ```
4. Generate the **Interactive Developer Docs** (`<project_root>/docs/dev-docs.html`,
   anti-AI-slop editorial UI, Focus Folder Tree, real code snippets BEFORE
   explanations, demo login accounts, bilingual ID/EN, dark/light mode, and
   Bug & Risk Radar):
   ```bash
   python "<skill_dir>/scripts/build_dev_docs.py" --root "<project_root>" --manifest "<project_root>/docs/.docs-manifest.json" --scan "<project_root>/docs/.scan-report.json" --out "<project_root>/docs/dev-docs.html"
   ```
5. Generate the **Final BRD PDF** (`<project_root>/docs/brd-final.pdf`) whenever
   `docs/brd-clarified.md` exists (MANDATORY for Path B / from-scratch builds
   where no initial BRD file existed; recommended for Path A as the locked
   sign-off record). Structure follows corporate BRD order (**Cover -> Auto
   Table of Contents -> Background -> Objectives & Scope -> Roles & Login
   Visibility -> Business Flowchart & Business Sequence Diagram [NO ERD in BRD;
   ERD stays in blueprint/dev-docs] -> End-to-End Annotated Screen Guide ->
   Business Decisions -> Closing & Sign-Off**):
   - Capture key desktop & mobile screenshots into `<project_root>/docs/screenshots/` (`.png`).
   - Populate `brdVisualGuide` inside `<project_root>/docs/.docs-manifest.json`
     (per [07-docs-schema.md](./references/07-docs-schema.md)) with:
     (a) `background`: problem context & why the system is needed;
     (b) `roleAccessMatrix`: for EVERY role, unified visible features
         (`visibleMenus` + `visibleData`) AND hidden/server-blocked items;
     (c) `flowchart` & `sequenceDiagram`: business-level process flowchart &
         role-to-system interaction sequence with numbered explanations
         (rendered offline as crisp native PDF vectors);
     (d) `endToEndWalkthrough`: ordered start-to-finish flow steps (preferring
         concise bullet lists) pairing each screenshot with visible & restricted
         elements;
     (e) `closing`: closing summary & release boundaries.
   - Run `build_brd_pdf.py` passing `--manifest`:
   ```bash
   uv run --with-requirements "<skill_dir>/scripts/requirements.txt" python "<skill_dir>/scripts/build_brd_pdf.py" --brd "<project_root>/docs/brd-clarified.md" --manifest "<project_root>/docs/.docs-manifest.json" --out "<project_root>/docs/brd-final.pdf"
   ```
6. Verify all generated output files exist, are non-empty, and report clickable
   links to the user along with a concise summary of open risks/watch-items.
