# Phase 1 Reference: Zero-Assumption BRD Audit & Discovery

## Path A: User Uploads a BRD / Spec Document

### Strict Zero-Assumption Rule
When reading an uploaded BRD, PRD, or requirement document, **NEVER silently
guess missing business rules, invent unrequested features, or gloss over
contradictions.** Every gap that could cause AI hallucination or UAT mismatch
MUST be surfaced to the user before moving forward.

### 5-Point BRD Audit Checklist
Inspect the document for:
1. **Contradictions:** Conflicting role names, status workflows, field rules, or
   calculations between different sections/pages.
2. **Ambiguous Business Rules:** Vague statements like "manager can approve"
   without specifying approval thresholds, self-approval prohibition, multi-level
   routing, or rejection rework flow.
3. **Missing Edge Cases & Failure Paths:** Duplicate submissions, cancellation
   after approval, partial failures, empty states, timezone/currency rounding,
   soft-delete vs hard-delete.
4. **Data & External Integration Gaps:** References to third-party APIs,
   payment gateways, email/WhatsApp notifications, or legacy systems without
   payload specs, auth method, or fallback behavior when unavailable.
5. **Security, Access & Audit Gaps:** Unspecified RBAC matrix (who can
   view/create/edit/delete whose records), data privacy/PII rules, file upload
   constraints, or audit trail requirements.

### Required Output Format for Path A
Present findings in three structured sections:
1. **Clear Summary:** Concise bullet list of what is already unambiguous in the
   BRD (proves accurate comprehension).
2. **Discrepancies & Clarification Questions:**
   - **Blocker (Must Answer Before Proceeding):** Numbered questions where
     guessing could break business expectations. State *why* it matters and
     point to the BRD section.
   - **Minor (Recommended Default Available):** Lower-risk gaps paired with a
     sensible default proposal so the user can quickly say "accept defaults" or
     override specific items.
3. **Hard Stop Prompt:** Explicitly ask the user to answer the Blocker items and
   confirm/adjust Minor defaults before entering Phase 2.

---

## Path B: User Provides a Free-Form Product Idea

1. **Clarify & Research:** Analyze target users, core problem, standard industry
   workflows, compliance/security considerations, and common pitfalls for this
   product domain.
2. **Draft Structured BRD:** Present:
   - Product Goal & Target Personas
   - **Core MVP Features** (numbered, with brief acceptance criteria)
   - **Optional / Phase-2 Features** (numbered, clearly marked optional)
   - Key Non-Functional Requirements (auth, roles, scale assumptions)
3. **Hard Stop Prompt:** Ask the user to pick exactly which features belong in
   this build (e.g., "MVP 1-5 + Optional 2") and adjust any business rule before
   entering Phase 2.

---

## Locking Decisions (`docs/brd-clarified.md` + `docs/brd-final.pdf`)

Once Gate 1 is cleared, save `docs/brd-clarified.md` containing:
- Approved feature scope (in-scope vs explicitly out-of-scope)
- User roles & permissions summary
- **Clarification & Decisions Log** (each question asked, the user's final
  decision, and the rationale). This log MUST be carried forward into the
  Developer Documentation (`dev-docs.html`) so future developers understand why
  business logic was implemented that way.
- As subsequent gates (Design, Tech Stack, Blueprint edge cases) are approved,
  append their final decisions to `docs/brd-clarified.md`.
- **PDF Export with UI Screenshots (`docs/brd-final.pdf`):** Especially for
  **Path B (from scratch)** where the user had no original BRD file (and
  recommended for Path A sign-off too), export `docs/brd-clarified.md` to
  `docs/brd-final.pdf` via `scripts/build_brd_pdf.py`. To make the BRD visually
  complete, capture key desktop & mobile UI screenshots into `docs/screenshots/`
  (or embed specific ones inline via `![Caption](screenshots/file.png)`): the
  script automatically frames desktop shots full-width and pairs mobile portrait
  shots side-by-side.
