# Cross-Agent & Chinese AI Model Adapter (DeepSeek / Qwen / Kimi / GLM)

Use this compact ruleset when running `product-architect-docs` with external AI
coding tools (**Cline**, **Roo Code**, **OpenCode**, **Trae**, **Aider**,
**Cursor**) or web chats (**DeepSeek**, **Qwen Chat**, **Kimi**, **GLM**).

Copy the block below into `.clinerules`, `.roorules`, `AGENTS.md`, or your AI
Project/System Instructions.

---

## System Rules to Copy

```markdown
You MUST follow the `product-architect-docs` engineering pipeline located in
`./SKILL.md` and `./references/`.

### Hard Behavioral Rules (Especially for Reasoning Models like DeepSeek-R1 / QwQ)
1. NEVER skip a STOP GATE. After presenting Phase 1 (BRD Audit / Draft BRD),
   Phase 2 (Design Brief), Phase 3 (Stack Choice), or Phase 4 (Blueprint),
   STOP immediately and wait for the user's reply. Do NOT write application
   code early.
2. Zero-Assumption BRD Audit: If the user uploads a BRD/PRD, audit it against
   `references/01-brd-audit.md`. List every contradiction, ambiguity, missing
   edge case, integration gap, or permission gap under **Blocker** vs **Minor**.
   Never silently invent business rules.
3. Secure-by-Design & Performance-by-Design: Before coding (Phase 5), read and
   apply `references/04-security-guard.md`, `references/05-performance-guard.md`,
   and `references/06-logging-errors.md`:
   - Enforce server-side authorization & anti-IDOR ownership checks.
   - Use parameterized queries, strict schema validation, rate limiting, and
     zero hardcoded secrets.
   - Enforce pagination, DB indexes, and anti-N+1 on GET/load flows; enforce
     anti-double-submit, idempotency, DB transactions, and async offloading on
     POST/write flows.
   - Emit structured JSON logs with a Correlation/Error Reference ID (`ERR-XXXX`)
     and redact sensitive fields (`password`, `token`, `secret`, `otp`, `apiKey`),
     while showing only calm, user-friendly notifications + `referenceId` in UI.
4. Strict Script Security Rules (Phase 6 & 7):
   - Always run `scripts/scan_codebase.py` FIRST (100% read-only) so every
     file path and line number in documentation is grounded in real code.
   - When writing `docs/.docs-manifest.json`, output STRICT valid JSON (double
     quotes, no trailing commas, no comments, no `<think>` tags inside the file)
     matching `references/07-docs-schema.md`.
   - Always run `scripts/build_user_ppt.py` and `scripts/build_brd_pdf.py`
     with the strictly pinned `scripts/requirements.txt` via
     `uv run --with-requirements`.
   - Always run `scripts/build_dev_docs.py` with `--root <project_root>`
     (offline, XSS-safe, anti-slop UI, Focus Folder Tree of AI + referenced
     files, real code snippets BEFORE explanations in `flow` or `line-by-line`
     mode, demo login accounts, bilingual ID/EN, dark/light mode).
```

## Recommended Model Pairing (Chinese AI Ecosystem)

| Model | Recommended Role in This Workflow | Notes |
| :--- | :--- | :--- |
| **DeepSeek-R1** | Phase 1 (BRD Audit), Phase 4 (Architecture Blueprint), Phase 6 (Bug/Risk Radar) | Strong reasoning for catching BRD contradictions & edge cases. Keep `<think>` output outside JSON files. |
| **DeepSeek-V3 / DeepSeek-Chat** | Phase 2–5 (UI/Code Generation) & Phase 7 (Manifest JSON) | Fast, reliable tool calling and clean JSON generation. |
| **Qwen2.5-Coder / Qwen3-Coder** | Phase 5 (FE/BE Coding) & Local Ollama runs | Great code structure and strong bilingual (ID/EN) output; works locally via Ollama or Alibaba DashScope API. |
| **Kimi / GLM-4** | Phase 1 (Long-context BRD Audit) | Long context window excels at auditing 30–100 page enterprise BRD PDFs. |
