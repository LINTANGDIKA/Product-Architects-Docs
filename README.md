# product-architect-docs

An end-to-end, model-agnostic **AI Agent Skill** for disciplined software delivery and automatic handover documentation.

Built for real-world consulting, software house, and enterprise workflows where **unverified AI assumptions**, **security/performance gaps**, and **missing handover documentation** cause painful UAT failures.

---

## What It Does

```text
[Start] User requests a new product
   │
   ├── Path A: Upload BRD / Spec Document
   │     └── Strict Zero-Assumption BRD Audit (Blocker vs Minor gaps)
   │           └── [STOP GATE 1: Lock answers in docs/brd-clarified.md]
   │
   └── Path B: Free-Form Idea
         └── Domain Research & Draft BRD (Core MVP vs Optional Features)
               └── [STOP GATE 1: User selects exact features]
   │
   ▼
[Phase 2] Anti-AI-Slop UI Design (Smart Routing: `impeccable` + `hallmark` + auto-install prompt + built-in rubric) ──► [STOP GATE 2]
[Phase 3] Tech Stack Selection (Fast MVP / Modern Scalable / Enterprise Standard) ──► [STOP GATE 3]
[Phase 4] Architecture Blueprint (Folders, DB Schema + Indexes, API Contracts)    ──► [STOP GATE 4]
[Phase 5] Secure & Fast Build
          • Security Guard (OWASP, Anti-IDOR, Schema Validation, Rate Limit)
          • Performance Guard (Fast Load/GET & Safe Post/POST)
          • Structured JSON Logging + Error Reference ID (`ERR-XXXX`) + Log Redaction
[Phase 6] Verification Gate (Build, Test, Read-Only Codebase Scan, Risk Audit)
[Phase 7] Auto-Generate Triple Handover Docs (Unified Swiss Editorial Anti-AI-Slop Design):
          1) docs/brd-final.pdf    — Swiss Editorial Enterprise BRD PDF (Full Cover, Auto-TOC,
                                     Background, Scope, Role Visibility Matrix, Native Vector
                                     Business Flowchart & Sequence Diagram, Annotated Screenshots,
                                     Business Decisions, and Corporate Sign-Off)
          2) docs/user-guide.pptx  — Executive Anti-Slop PowerPoint Deck with Real Screenshots,
                                     Role Boundaries, Mobile Showcase, Governance & Release Scope
          3) docs/dev-docs.html    — Offline, XSS-safe, Anti-AI-Slop interactive Developer Docs
                                     (Focus Folder Tree [AI + Referenced], Code-First Explanations
                                      [Flow Logic / Line-by-Line], Demo Login Table, Bilingual ID/EN,
                                      Dark/Light, Request Journeys, Bug & Risk Radar)
```

Also supports **Sync Mode** to scan an existing or updated codebase and regenerate both handover documents without starting over.

---

## Script Security Guarantees (Strict)

All automation scripts in `scripts/` follow three non-negotiable security rules:

1. **Strictly Pinned Dependencies (`scripts/requirements.txt`):**
   - `python-pptx==1.0.2`, `lxml==6.2.1`, `pillow==13.0.0`, `XlsxWriter==3.3.7`, `typing-extensions==4.16.0`, `fpdf2==2.9.0`, `fonttools==4.69.1`, `defusedxml==0.7.1` — audited with `pip-audit` (**0 known vulnerabilities**).
   - Never auto-upgrades to unpinned `@latest` packages.
2. **100% Read-Only Scanner (`scripts/scan_codebase.py`):**
   - Python standard library only. Never imports, evaluates (`eval`/`exec`), or executes scanned repository code.
   - Automatically skips `.env`, private keys (`*.pem`, `*.key`), lockfiles, `node_modules`, `vendor`, `storage`, `bootstrap/cache`, and build folders.
   - Includes full read-only PHP (`class`/`interface`/`trait`/`enum`/`method`), JS/TS, Python, Go, SQL, and route line-number extraction.
3. **Zero-XSS Offline Dev Docs (`scripts/build_dev_docs.py`):**
   - 100% self-contained offline HTML (no external CDN requests that could leak repo metadata).
   - Strict `html.escape`, safe JSON embedding (`</script>` breakout prevented), and DOM `textContent`-only rendering.

---

## Optional Companion Anti-AI-Slop Skills (Auto-Detected in Phase 2)

During Phase 2, `product-architect-docs` automatically checks for these vetted open-source design skills and offers to install them from their official GitHub repositories (with your confirmation) if missing:

| Skill | Best Used For | Official GitHub Source | Install Command |
| :--- | :--- | :--- | :--- |
| **`impeccable`** | Web Apps, Dashboards, Enterprise Portals, Forms (`Operate` mode) | https://github.com/pbakaus/impeccable | `npx impeccable install` (or `npx skills add pbakaus/impeccable -g`) |
| **`hallmark`** | Public Websites, Landing Pages, Marketing, Showcases (`sloplint.mjs`) | https://github.com/Nutlope/hallmark | `npx skills add nutlope/hallmark -g` |

When both are installed, `product-architect-docs` uses **Smart Routing** (`hallmark` for public marketing surfaces, `impeccable` for authenticated app/dashboard surfaces, and optional cross-auditing in Phase 6) with zero style clashes.

---

## Multi-AI & Cross-Agent Compatibility

This skill follows the open `SKILL.md` Agent Skills convention and is **100% model-agnostic**. It works with Gemini, Claude, GPT, and **Chinese AI models (DeepSeek V3/R1, Qwen Coder, Kimi, GLM)**.

### 1. Antigravity
Clone into your global or workspace skills folder:
```bash
git clone https://github.com/LINTANGDIKA/Product-Architects-Docs.git ~/.gemini/config/skills/product-architect-docs
# or per-project:
git clone https://github.com/LINTANGDIKA/Product-Architects-Docs.git .agents/skills/product-architect-docs
```

### 2. DeepSeek (V3 / R1), Qwen Coder, Kimi & GLM
Use via **Cline / Roo Code (VS Code)**, **OpenCode**, **Trae**, **Aider**, or **Ollama**:
1. Clone this repository into `.agents/skills/product-architect-docs/` inside your workspace.
2. Configure your preferred model provider (DeepSeek API, Alibaba DashScope for Qwen, Moonshot Kimi, Zhipu GLM, OpenRouter, or local Ollama).
3. Copy the compact rules from [`adapters/cross-agent-prompt.md`](./adapters/cross-agent-prompt.md) into `.clinerules`, `.roorules`, or `AGENTS.md`.

### 3. Claude Code / Cursor / Codex / Gemini CLI
- **Claude Code:** Clone to `~/.claude/skills/product-architect-docs` or `.claude/skills/product-architect-docs`.
- **Cursor:** Clone to `.cursor/skills/product-architect-docs`.
- **Codex / Gemini CLI:** Clone to `.agents/skills/product-architect-docs`.

### 4. Web Chat AI (DeepSeek Web / Qwen Chat / ChatGPT / Claude Web)
Paste [`adapters/cross-agent-prompt.md`](./adapters/cross-agent-prompt.md) + `SKILL.md` into your Project/System Instructions, then run the 3 Python scripts locally in your terminal during Phase 6–7.

---

## Running the Scripts Directly

**Prerequisites:** Python 3.10+ and [`uv`](https://docs.astral.sh/uv/) (for isolated pinned `.pptx` generation).

```bash
# 1. Read-only codebase scan (exact line numbers + static risk radar)
python scripts/scan_codebase.py --root /path/to/project --out /path/to/project/docs/.scan-report.json

# 2. Generate User Guide PowerPoint (.pptx) using strictly pinned dependencies
uv run --with-requirements scripts/requirements.txt python scripts/build_user_ppt.py \
  --manifest /path/to/project/docs/.docs-manifest.json \
  --out /path/to/project/docs/user-guide.pptx

# 3. Generate Anti-AI-Slop Interactive Dev Docs (.html) with Code-First Explanations, Focus Tree & Demo Logins
python scripts/build_dev_docs.py \
  --root /path/to/project \
  --manifest /path/to/project/docs/.docs-manifest.json \
  --scan /path/to/project/docs/.scan-report.json \
  --out /path/to/project/docs/dev-docs.html

# 4. Generate Executive Locked BRD PDF (.pdf) with Role Visibility & End-to-End Visual Walkthrough
uv run --with-requirements scripts/requirements.txt python scripts/build_brd_pdf.py \
  --brd /path/to/project/docs/brd-clarified.md \
  --manifest /path/to/project/docs/.docs-manifest.json \
  --out /path/to/project/docs/brd-final.pdf
```

---

## Repository Structure

```text
product-architect-docs/
├── SKILL.md                         # Core orchestrator (Phases 1-7 & STOP gates)
├── README.md                        # Documentation & cross-agent setup guide
├── LICENSE                          # MIT License
├── .gitignore
├── adapters/
│   └── cross-agent-prompt.md        # Adapter for DeepSeek, Qwen, Kimi, GLM, Cline, Roo Code
├── references/
│   ├── 01-brd-audit.md              # Zero-Assumption BRD Audit & Research-to-BRD
│   ├── 02-design-antislop.md        # Anti-AI-Slop Smart Routing (`impeccable` + `hallmark` + GitHub sources)
│   ├── 03-tech-stacks.md            # Fast MVP / Modern Scalable / Enterprise stacks & Blueprint
│   ├── 04-security-guard.md         # OWASP Top 10, Anti-IDOR, Rate-Limit, Secrets, Audit
│   ├── 05-performance-guard.md      # Fast Load (GET) & Safe Post (POST) patterns
│   ├── 06-logging-errors.md         # Structured JSON Logs, Correlation ID, Log Redaction
│   ├── 07-docs-schema.md            # Manifest schema for PPT, BRD PDF & HTML generators
│   └── 08-local-db-recovery.md      # Guarded on-demand XAMPP/MariaDB Aria-log recovery runbook
└── scripts/
    ├── requirements.txt             # Pinned, pip-audit-verified dependencies (0 CVEs)
    ├── scan_codebase.py             # 100% read-only scanner (PHP/TS/JS/Py/Go/SQL) + risk radar
    ├── build_brd_pdf.py             # Executive BRD PDF (.pdf) generator with UI screenshots appendix
    ├── build_user_ppt.py            # User Guide PowerPoint (.pptx) generator
    └── build_dev_docs.py            # Offline, XSS-safe Dev Docs (.html) with Folder Tree
```

---

## License

MIT License — see [LICENSE](./LICENSE).
