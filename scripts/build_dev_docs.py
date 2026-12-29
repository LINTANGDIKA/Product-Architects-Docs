#!/usr/bin/env python3
"""
Interactive, Bilingual (ID/EN), Dark/Light Developer Documentation HTML Generator (v2.0).

Upgrades in v2.0:
- Anti-AI-Slop Editorial Technical UI (aligned with `impeccable` Craft Floor):
  warm alabaster light / architectural graphite dark palette, calm petrol accent,
  zero eyebrows/kickers, zero card-in-card nesting, zero one-sided accent bars,
  authored inline SVG icons, hairline dividers, and tabular numerals.
- Real Source Code Snippets BEFORE Explanations (read-only from project files,
  zero AI token waste for copying code!), supporting two modes:
    1) `flow` (default, token-efficient): bundles the logic block + explanation underneath.
    2) `line-by-line` (opt-in): renders annotated line-by-line source table.
- Focus Folder Tree ("Fokus Proyek: AI + Rujukan" default vs "Semua File"):
  hides untouched framework boilerplate by default while ALWAYS including
  every file created/edited by AI AND every file referenced from Journeys,
  Risks, APIs, Audits, or Architecture so cross-links never break.
- Demo Login Accounts table on Overview & Setup with 1-click Copy email/password.

Security guarantees:
- Python standard library only (zero external runtime dependencies).
- Self-contained offline HTML (no external CDN scripts/fonts).
- Strictly read-only file slicing with project-root path containment and
  automatic blocking of sensitive files (.env, *.pem, *.key).
- Strictly XSS-safe: html.escape() + safe JSON script escaping + textContent-only DOM.
"""

from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path
from typing import Any

SENSITIVE_FILE_RE = re.compile(r"(?:^\.env(?:\..+)?$|\.(?:pem|key|pfx|p12|crt|jks|keystore)$)", re.IGNORECASE)
ALLOWED_ENV_TEMPLATES = {".env.example", ".env.sample", ".env.template"}
LINE_RANGE_RE = re.compile(r"L?(\d+)(?:\s*[-–]\s*L?(\d+))?")
EVIDENCE_FILE_RE = re.compile(r"([A-Za-z0-9_.\-/]+\.[A-Za-z0-9]{1,8})(?::L?\d+)?")

# Untouched framework boilerplate patterns (used ONLY as fallback when authoredFiles is omitted)
BOILERPLATE_HINTS = (
    "backend/config/",
    "backend/lang/",
    "backend/public/",
    "backend/bootstrap/",
    "backend/routes/console.php",
    "backend/routes/web.php",
    "backend/database/factories/",
    "backend/phpunit.xml",
    "config/app.php",
    "config/auth.php",
    "config/cache.php",
    "config/filesystems.php",
    "config/logging.php",
    "config/mail.php",
    "config/queue.php",
    "config/services.php",
    "config/session.php",
)

MAX_SNIPPET_LINES = 85


def safe_json_for_script(obj: Any) -> str:
    """Serialize JSON safely for embedding inside a <script type="application/json"> tag."""
    raw = json.dumps(obj, ensure_ascii=False)
    return (
        raw.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def parse_line_range(spec: Any) -> tuple[int, int] | None:
    if spec is None:
        return None
    m = LINE_RANGE_RE.search(str(spec))
    if not m:
        return None
    start = int(m.group(1))
    end = int(m.group(2)) if m.group(2) else start
    if start < 1:
        start = 1
    if end < start:
        end = start
    return start, end


def read_safe_snippet(project_root: Path | None, rel_path: str, lines_spec: Any) -> dict[str, Any] | None:
    """Read exact source lines strictly read-only, inside project_root, skipping secret files."""
    if not project_root or not rel_path:
        return None
    rng = parse_line_range(lines_spec)
    if not rng:
        return None
    start, end = rng

    fname = Path(rel_path).name
    if fname.lower() not in ALLOWED_ENV_TEMPLATES and SENSITIVE_FILE_RE.search(fname):
        return None

    candidate = (project_root / rel_path).resolve()
    try:
        candidate.relative_to(project_root.resolve())
    except ValueError:
        return None
    if not candidate.is_file():
        return None

    try:
        raw = candidate.read_bytes()
    except OSError:
        return None
    if b"\x00" in raw[:4096]:
        return None

    all_lines = raw.decode("utf-8", errors="replace").splitlines()
    if not all_lines or start > len(all_lines):
        return None

    clamped_end = min(end, len(all_lines))
    truncated = False
    if clamped_end - start + 1 > MAX_SNIPPET_LINES:
        clamped_end = start + MAX_SNIPPET_LINES - 1
        truncated = True

    sliced = [{"n": idx, "code": all_lines[idx - 1]} for idx in range(start, clamped_end + 1)]
    return {
        "start": start,
        "end": clamped_end,
        "truncated": truncated,
        "lines": sliced,
    }


def merge_risks(manifest_risks: list[dict[str, Any]], scan_risks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()

    for src_name, items in (("architecture", manifest_risks), ("static-scan", scan_risks)):
        for r in items:
            key = (str(r.get("file", "")), str(r.get("lines", "")), str(r.get("ruleId") or r.get("title", "")))
            if key in seen:
                continue
            seen.add(key)
            item = dict(r)
            item.setdefault("source", src_name)
            merged.append(item)

    sev_rank = {"High": 0, "Medium": 1, "Low": 2}
    merged.sort(key=lambda x: (sev_rank.get(str(x.get("severity", "Low")), 9), str(x.get("file", ""))))
    return merged


def collect_referenced_files(dev_docs: dict[str, Any], merged_risks: list[dict[str, Any]], known_paths: set[str]) -> set[str]:
    """Collect every file referenced from any menu outside Explorer so no link ever breaks."""
    refs: set[str] = set()

    def add_if_known(p: str | None) -> None:
        if not p:
            return
        norm = str(p).replace("\\", "/").strip()
        if norm in known_paths:
            refs.add(norm)

    for fpath in (dev_docs.get("fileNotes") or {}).keys():
        add_if_known(fpath)
    for ly in dev_docs.get("architectureLayers") or []:
        add_if_known(ly.get("entryPath"))
    for j in dev_docs.get("requestJourneys") or []:
        for st in j.get("steps") or []:
            add_if_known(st.get("file"))
    for ep in dev_docs.get("apiEndpoints") or []:
        add_if_known(ep.get("file"))
    for r in merged_risks:
        add_if_known(r.get("file"))
    for audit_key in ("securityAudit", "performanceAudit"):
        for item in dev_docs.get(audit_key) or []:
            ev = str(item.get("evidence") or "")
            for m in EVIDENCE_FILE_RE.finditer(ev):
                add_if_known(m.group(1))

    return refs


def compute_focus_metadata(
    files: list[dict[str, Any]],
    dev_docs: dict[str, Any],
    merged_risks: list[dict[str, Any]],
) -> tuple[set[str], set[str]]:
    known_paths = {f["path"] for f in files}
    referenced = collect_referenced_files(dev_docs, merged_risks, known_paths)

    explicit_authored = {
        str(p).replace("\\", "/").strip()
        for p in (dev_docs.get("authoredFiles") or [])
        if str(p).replace("\\", "/").strip() in known_paths
    }

    if explicit_authored:
        authored = explicit_authored
    else:
        # Sensible fallback when authoredFiles wasn't explicitly listed:
        # include custom app source files while filtering untouched framework boilerplate
        authored = set()
        for f in files:
            p = f["path"]
            low = p.lower()
            if any(low == bp or low.startswith(bp) for bp in BOILERPLATE_HINTS):
                continue
            authored.add(p)

    return authored, referenced


def enrich_dev_docs_with_snippets(dev_docs: dict[str, Any], project_root: Path | None) -> dict[str, Any]:
    """Attach read-only real code snippets to fileNotes highlights, lineNotes, and journey steps."""
    enriched = json.loads(json.dumps(dev_docs))

    # 1. File Notes: keyHighlights + optional lineNotes
    file_notes = enriched.get("fileNotes") or {}
    for fpath, note in file_notes.items():
        if not isinstance(note, dict):
            continue
        for hl in note.get("keyHighlights") or []:
            if isinstance(hl, dict) and not hl.get("snippet") and hl.get("lines"):
                snip = read_safe_snippet(project_root, fpath, hl.get("lines"))
                if snip:
                    hl["snippet"] = snip
        for ln in note.get("lineNotes") or []:
            if isinstance(ln, dict) and not ln.get("snippet"):
                start = ln.get("line") or ln.get("lines")
                end = ln.get("endLine")
                spec = f"{start}-{end}" if (start and end) else start
                snip = read_safe_snippet(project_root, fpath, spec)
                if snip:
                    ln["snippet"] = snip

    # 2. Request Journeys: attach compact code preview to each step when lines are given
    for j in enriched.get("requestJourneys") or []:
        for st in j.get("steps") or []:
            if isinstance(st, dict) and not st.get("snippet") and st.get("file") and st.get("lines"):
                snip = read_safe_snippet(project_root, st["file"], st["lines"])
                if snip:
                    # Keep journey step previews compact (max 30 lines)
                    if len(snip["lines"]) > 30:
                        snip["lines"] = snip["lines"][:30]
                        snip["end"] = snip["lines"][-1]["n"]
                        snip["truncated"] = True
                    st["snippet"] = snip

    return enriched


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="id" data-theme="dark">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>__PAGE_TITLE__</title>
<style>
  :root {
    --bg: #faf9f7;
    --surface: #ffffff;
    --surface-subtle: #f3f1ec;
    --surface-hover: #eae6de;
    --border: #e2ddd4;
    --border-strong: #cfc8bc;
    --text: #171614;
    --text-2: #57534e;
    --text-3: #78716c;
    --accent: #0e5a64;
    --accent-soft: #e6f2f4;
    --accent-border: #b8dce1;
    --high: #b91c1c;
    --high-soft: #fef2f2;
    --med: #a16207;
    --med-soft: #fefce8;
    --low: #1d4ed8;
    --low-soft: #eff6ff;
    --pass: #15803d;
    --pass-soft: #f0fdf4;
    --code-bg: #16181d;
    --code-bar: #1e2128;
    --code-border: #2a2e37;
    --code-text: #e6e8ec;
    --code-gutter: #767f90;
    --selection-bg: rgba(14, 90, 100, 0.18);
    --focus-ring: #0e5a64;
    --shadow-sm: 0 1px 2px rgba(23, 22, 20, 0.05);
  }
  [data-theme="dark"] {
    --bg: #111214;
    --surface: #17191d;
    --surface-subtle: #1e2127;
    --surface-hover: #262a32;
    --border: #2a2e37;
    --border-strong: #3a404d;
    --text: #f1f2f4;
    --text-2: #a0a7b4;
    --text-3: #757d8c;
    --accent: #5cc4cf;
    --accent-soft: rgba(92, 196, 207, 0.12);
    --accent-border: rgba(92, 196, 207, 0.30);
    --high: #f87171;
    --high-soft: rgba(248, 113, 113, 0.12);
    --med: #facc15;
    --med-soft: rgba(250, 204, 21, 0.12);
    --low: #93c5fd;
    --low-soft: rgba(147, 197, 253, 0.12);
    --pass: #4ade80;
    --pass-soft: rgba(74, 222, 128, 0.12);
    --code-bg: #0c0d10;
    --code-bar: #13151a;
    --code-border: #252932;
    --code-text: #e6e8ec;
    --code-gutter: #616978;
    --selection-bg: rgba(92, 196, 207, 0.24);
    --focus-ring: #5cc4cf;
    --shadow-sm: 0 2px 8px rgba(0, 0, 0, 0.28);
  }

  * { box-sizing: border-box; }
  ::selection { background: var(--selection-bg); }
  :focus-visible { outline: 2px solid var(--focus-ring); outline-offset: 2px; }
  *::-webkit-scrollbar { width: 8px; height: 8px; }
  *::-webkit-scrollbar-track { background: transparent; }
  *::-webkit-scrollbar-thumb { background: var(--border-strong); border-radius: 99px; }

  body {
    margin: 0;
    font-family: "Inter", "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.58;
    font-size: 14px;
    -webkit-font-smoothing: antialiased;
    caret-color: var(--accent);
  }

  .layout {
    display: grid;
    grid-template-columns: 248px minmax(0, 1fr);
    min-height: 100vh;
  }

  /* Sidebar — quiet architectural rail */
  .sidebar {
    background: var(--surface);
    border-right: 1px solid var(--border);
    padding: 20px 14px;
    position: sticky;
    top: 0;
    height: 100vh;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 18px;
  }
  .brand {
    padding: 2px 6px 14px;
    border-bottom: 1px solid var(--border);
  }
  .brand-title {
    font-size: 17px;
    font-weight: 700;
    letter-spacing: -0.02em;
    margin: 0;
  }
  .brand-meta {
    font-size: 12px;
    color: var(--text-2);
    margin-top: 3px;
    font-variant-numeric: tabular-nums;
  }
  .controls {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6px;
  }
  .btn-toggle {
    border: 1px solid var(--border);
    background: var(--surface-subtle);
    color: var(--text);
    padding: 6px 8px;
    border-radius: 7px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    transition: background 0.14s ease, border-color 0.14s ease;
  }
  .btn-toggle:hover {
    background: var(--surface-hover);
    border-color: var(--border-strong);
  }
  .nav {
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .nav-btn {
    width: 100%;
    text-align: left;
    border: 1px solid transparent;
    background: transparent;
    color: var(--text-2);
    padding: 8px 10px;
    border-radius: 7px;
    font-size: 13.5px;
    font-weight: 500;
    cursor: pointer;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    transition: background 0.12s ease, color 0.12s ease;
  }
  .nav-btn-left {
    display: inline-flex;
    align-items: center;
    gap: 9px;
    min-width: 0;
  }
  .nav-btn:hover {
    background: var(--surface-subtle);
    color: var(--text);
  }
  .nav-btn.active {
    background: var(--accent-soft);
    color: var(--accent);
    border-color: var(--accent-border);
    font-weight: 600;
  }

  /* Main content — generous editorial measure */
  .main {
    padding: 28px 40px 72px;
    max-width: 1240px;
    width: 100%;
    min-width: 0;
  }
  .topbar {
    display: flex;
    flex-wrap: wrap;
    gap: 16px;
    justify-content: space-between;
    align-items: flex-end;
    padding-bottom: 18px;
    margin-bottom: 24px;
    border-bottom: 1px solid var(--border);
  }
  .page-title {
    font-size: 23px;
    font-weight: 700;
    letter-spacing: -0.025em;
    margin: 0;
    line-height: 1.25;
  }
  .page-sub {
    color: var(--text-2);
    margin: 5px 0 0;
    font-size: 13.5px;
    max-width: 68ch;
  }
  .search-wrap {
    position: relative;
    width: 310px;
    max-width: 100%;
  }
  .search-icon {
    position: absolute;
    left: 11px;
    top: 50%;
    transform: translateY(-50%);
    color: var(--text-3);
    pointer-events: none;
  }
  .search-input {
    width: 100%;
    padding: 8px 12px 8px 34px;
    border-radius: 8px;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--text);
    font-size: 13px;
  }
  .search-input::placeholder { color: var(--text-3); }

  /* Compact architectural metrics strip (replaces generic big-card grid) */
  .metrics-strip {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(145px, 1fr));
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    overflow: hidden;
    margin-bottom: 24px;
  }
  .metric-cell {
    padding: 13px 16px;
    border-right: 1px solid var(--border);
  }
  .metric-cell:last-child { border-right: none; }
  .metric-k {
    font-size: 11.5px;
    color: var(--text-2);
    font-weight: 500;
  }
  .metric-v {
    font-size: 20px;
    font-weight: 700;
    letter-spacing: -0.02em;
    margin-top: 2px;
    font-variant-numeric: tabular-nums;
  }

  /* Flat architectural panels — zero nested cards */
  .panel {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 20px 22px;
    box-shadow: var(--shadow-sm);
  }
  .section-block {
    padding-top: 22px;
    margin-top: 22px;
    border-top: 1px solid var(--border);
  }
  .section-block:first-child {
    padding-top: 0;
    margin-top: 0;
    border-top: none;
  }
  .sec-h {
    font-size: 16px;
    font-weight: 700;
    letter-spacing: -0.015em;
    margin: 0 0 12px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    flex-wrap: wrap;
  }
  .prose {
    max-width: 72ch;
    color: var(--text-2);
    margin: 0;
  }
  .stack-lg { display: flex; flex-direction: column; gap: 20px; }
  .stack-md { display: flex; flex-direction: column; gap: 14px; }
  .grid-2 {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
    gap: 18px;
  }

  /* Badges & Pills */
  .badge {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 2px 8px;
    border-radius: 6px;
    font-size: 11px;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }
  .badge-high { background: var(--high-soft); color: var(--high); }
  .badge-medium { background: var(--med-soft); color: var(--med); }
  .badge-low { background: var(--low-soft); color: var(--low); }
  .badge-pass { background: var(--pass-soft); color: var(--pass); }
  .badge-accent { background: var(--accent-soft); color: var(--accent); border: 1px solid var(--accent-border); }
  .badge-neutral { background: var(--surface-subtle); color: var(--text-2); border: 1px solid var(--border); }

  .pill-row {
    display: flex;
    flex-wrap: wrap;
    gap: 7px;
    align-items: center;
  }
  .filter-chip {
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--text-2);
    padding: 5px 11px;
    border-radius: 7px;
    font-size: 12.5px;
    font-weight: 500;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    transition: background 0.12s ease, border-color 0.12s ease;
  }
  .filter-chip:hover { background: var(--surface-subtle); color: var(--text); }
  .filter-chip.active {
    background: var(--accent-soft);
    color: var(--accent);
    border-color: var(--accent-border);
    font-weight: 600;
  }
  .segmented {
    display: inline-flex;
    background: var(--surface-subtle);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 2px;
    gap: 2px;
  }
  .seg-btn {
    border: none;
    background: transparent;
    color: var(--text-2);
    padding: 5px 10px;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 5px;
  }
  .seg-btn.active {
    background: var(--surface);
    color: var(--text);
    box-shadow: var(--shadow-sm);
  }

  /* Source Code Blocks (Code FIRST, then Explanation) */
  .code-frame {
    border: 1px solid var(--code-border);
    border-radius: 8px;
    overflow: hidden;
    background: var(--code-bg);
    margin: 10px 0;
  }
  .code-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    padding: 7px 12px;
    background: var(--code-bar);
    border-bottom: 1px solid var(--code-border);
    color: var(--code-text);
    font-size: 12px;
  }
  .code-scroll {
    overflow-x: auto;
    max-height: 400px;
    overflow-y: auto;
    padding: 10px 0;
    font-family: "JetBrains Mono", "Cascadia Code", Consolas, monospace;
    font-size: 12.2px;
    line-height: 1.55;
    color: var(--code-text);
  }
  .code-row {
    display: grid;
    grid-template-columns: 48px minmax(0, 1fr);
    padding: 0 14px 0 0;
  }
  .code-row:hover { background: rgba(255, 255, 255, 0.04); }
  .code-ln {
    text-align: right;
    padding-right: 12px;
    color: var(--code-gutter);
    user-select: none;
    font-variant-numeric: tabular-nums;
  }
  .code-txt {
    white-space: pre;
    color: var(--code-text);
  }
  .code-trunc {
    padding: 6px 14px;
    font-size: 11.5px;
    color: var(--code-gutter);
    border-top: 1px solid var(--code-border);
  }

  /* Line-by-line annotated table */
  .lbl-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12.5px;
  }
  .lbl-table td {
    padding: 7px 10px;
    border-bottom: 1px solid var(--code-border);
    vertical-align: top;
  }
  .lbl-code-cell {
    background: var(--code-bg);
    color: var(--code-text);
    font-family: "JetBrains Mono", "Cascadia Code", Consolas, monospace;
    width: 56%;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .lbl-note-cell {
    background: var(--surface-subtle);
    color: var(--text);
    width: 44%;
    font-family: inherit;
  }

  /* Explain callout right below code (hairline top, NOT nested card) */
  .code-explain {
    background: var(--surface-subtle);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 12px 14px;
    margin-top: 8px;
  }
  .code-explain-label {
    font-size: 11.5px;
    font-weight: 700;
    color: var(--accent);
    margin-bottom: 4px;
  }
  .code-explain p {
    margin: 0;
    color: var(--text);
    max-width: 72ch;
  }
  .code-explain ul {
    margin: 6px 0 0;
    padding-left: 18px;
    color: var(--text-2);
  }
  .code-explain li { margin-bottom: 3px; }

  .cmd-box {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    background: var(--code-bg);
    color: var(--code-text);
    border: 1px solid var(--code-border);
    padding: 9px 12px;
    border-radius: 8px;
    font-family: "JetBrains Mono", "Cascadia Code", Consolas, monospace;
    font-size: 12.2px;
    margin-top: 5px;
    overflow-x: auto;
  }
  .copy-btn {
    border: 1px solid var(--code-border);
    background: var(--code-bar);
    color: var(--code-text);
    padding: 4px 9px;
    border-radius: 6px;
    font-size: 11px;
    font-weight: 600;
    cursor: pointer;
    flex-shrink: 0;
    display: inline-flex;
    align-items: center;
    gap: 5px;
  }
  .copy-btn:hover { border-color: var(--accent); color: var(--accent); }
  .copy-inline {
    border: 1px solid var(--border);
    background: var(--surface-subtle);
    color: var(--text-2);
    padding: 2px 7px;
    border-radius: 5px;
    font-size: 11px;
    font-weight: 600;
    cursor: pointer;
    margin-left: 6px;
  }
  .copy-inline:hover { border-color: var(--accent); color: var(--accent); }

  .line-pill {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-family: "JetBrains Mono", "Cascadia Code", Consolas, monospace;
    font-size: 11.8px;
    background: var(--surface-subtle);
    border: 1px solid var(--border);
    color: var(--accent);
    padding: 3px 8px;
    border-radius: 6px;
    cursor: pointer;
    max-width: 100%;
    text-align: left;
    overflow-wrap: anywhere;
  }
  .line-pill:hover { border-color: var(--accent); background: var(--accent-soft); }

  /* Explorer layout */
  .explorer-controls {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
  }
  .explorer-grid {
    display: grid;
    grid-template-columns: 330px minmax(0, 1fr);
    gap: 18px;
    align-items: start;
  }
  .tree-panel {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 12px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .tree-toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    padding-bottom: 8px;
    border-bottom: 1px solid var(--border);
  }
  .mini-btn {
    border: 1px solid var(--border);
    background: var(--surface-subtle);
    color: var(--text-2);
    padding: 3px 8px;
    border-radius: 6px;
    font-size: 11px;
    font-weight: 600;
    cursor: pointer;
  }
  .mini-btn:hover { color: var(--text); border-color: var(--border-strong); }
  .file-tree {
    max-height: 70vh;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 1px;
  }
  .tree-children {
    margin-left: 11px;
    padding-left: 8px;
    border-left: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    gap: 1px;
  }
  .folder-btn {
    width: 100%;
    text-align: left;
    border: 1px solid transparent;
    background: transparent;
    color: var(--text);
    padding: 5px 7px;
    border-radius: 6px;
    cursor: pointer;
    font-size: 12.5px;
    font-weight: 600;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 6px;
  }
  .folder-btn:hover { background: var(--surface-subtle); }
  .folder-left {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    min-width: 0;
  }
  .folder-name {
    font-family: "JetBrains Mono", "Cascadia Code", Consolas, monospace;
    font-size: 12.2px;
    overflow-wrap: anywhere;
  }
  .folder-meta {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    flex-shrink: 0;
    font-size: 11px;
    color: var(--text-3);
    font-variant-numeric: tabular-nums;
  }
  .file-item {
    width: 100%;
    text-align: left;
    border: 1px solid transparent;
    background: transparent;
    color: var(--text-2);
    padding: 5px 7px;
    border-radius: 6px;
    cursor: pointer;
    font-size: 12.2px;
    font-family: "JetBrains Mono", "Cascadia Code", Consolas, monospace;
    display: flex;
    justify-content: space-between;
    gap: 8px;
    align-items: center;
  }
  .file-item-left {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    min-width: 0;
  }
  .file-item-name { min-width: 0; overflow-wrap: anywhere; }
  .file-item-right { display: inline-flex; align-items: center; gap: 4px; flex-shrink: 0; }
  .file-item:hover { background: var(--surface-subtle); color: var(--text); }
  .file-item.active {
    background: var(--accent-soft);
    border-color: var(--accent-border);
    color: var(--accent);
    font-weight: 600;
  }

  /* Clean flat list rows (no card-in-card, no left-bar accent) */
  .entry-row {
    padding: 16px 0;
    border-bottom: 1px solid var(--border);
  }
  .entry-row:first-child { padding-top: 0; }
  .entry-row:last-child { border-bottom: none; padding-bottom: 0; }
  .entry-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 6px;
  }

  /* Tables */
  .table-wrap { overflow-x: auto; }
  table.data-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
  }
  table.data-table th, table.data-table td {
    text-align: left;
    padding: 9px 11px;
    border-bottom: 1px solid var(--border);
    vertical-align: top;
  }
  table.data-table th {
    color: var(--text-3);
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }
  table.data-table tbody tr:last-child td { border-bottom: none; }

  .notice-bar {
    background: var(--accent-soft);
    border: 1px solid var(--accent-border);
    color: var(--text);
    padding: 9px 13px;
    border-radius: 8px;
    font-size: 12.5px;
    margin-bottom: 12px;
  }

  .mono { font-family: "JetBrains Mono", "Cascadia Code", Consolas, monospace; font-size: 12.2px; }
  td.mono, h2.mono { overflow-wrap: anywhere; }
  .muted { color: var(--text-2); }
  .layout > *, .grid-2 > *, .explorer-grid > *, .stack-lg > *, .stack-md > * { min-width: 0; }

  @media (max-width: 960px) {
    .layout { grid-template-columns: 1fr; }
    .sidebar { position: static; height: auto; border-right: none; border-bottom: 1px solid var(--border); }
    .explorer-grid, .grid-2 { grid-template-columns: minmax(0, 1fr); }
    .metrics-strip { grid-template-columns: repeat(2, 1fr); }
    .metric-cell { border-bottom: 1px solid var(--border); }
    .table-wrap table.data-table { min-width: 560px; }
    .main { padding: 20px 16px 56px; }
  }
</style>
</head>
<body>
<div class="layout">
  <aside class="sidebar">
    <div class="brand">
      <h1 class="brand-title" id="brandName"></h1>
      <div class="brand-meta" id="brandMeta"></div>
    </div>
    <div class="controls">
      <button class="btn-toggle" id="langBtn" type="button"></button>
      <button class="btn-toggle" id="themeBtn" type="button"></button>
    </div>
    <nav class="nav" id="navMenu"></nav>
  </aside>
  <main class="main">
    <header class="topbar">
      <div>
        <h2 class="page-title" id="viewTitle"></h2>
        <p class="page-sub" id="viewSub"></p>
      </div>
      <div class="search-wrap">
        <span class="search-icon" id="searchIconSlot"></span>
        <input class="search-input" id="searchInput" type="search" placeholder="Cari file, risiko, API... (/)" />
      </div>
    </header>
    <div id="contentRoot"></div>
  </main>
</div>

<script id="doc-payload" type="application/json">__PAYLOAD_JSON__</script>
<script>
(function () {
  "use strict";

  const DATA = JSON.parse(document.getElementById("doc-payload").textContent);

  const UI = {
    id: {
      searchPlaceholder: "Cari file, risiko bug, API... (/)",
      nav: {
        overview: "Ringkasan & Setup",
        journeys: "Alur Request",
        explorer: "Jelajah Kode",
        risks: "Radar Risiko",
        audits: "Audit Security & Perf",
        ops: "Log, Error & Keputusan"
      },
      sub: {
        overview: "Arsitektur sistem, akun demo login, dan perintah cepat menjalankan proyek secara lokal.",
        journeys: "Telusuri perjalanan request dari UI sampai Database lengkap dengan cuplikan kode dan baris asli.",
        explorer: "Cuplikan kode tampil lebih dulu diikuti penjelasannya. Default fokus pada file proyek (AI & rujukan).",
        risks: "Daftar potensi bug, celah keamanan, dan bottleneck performa di kemudian hari.",
        audits: "Hasil verifikasi keamanan, performa load/post data, serta katalog endpoint API.",
        ops: "Panduan Correlation ID, matriks kode error user vs developer, dan keputusan bisnis BRD."
      },
      stats: {
        focusFiles: "File Proyek (AI)",
        allFiles: "Total File Dipindai",
        lines: "Baris Kode",
        risks: "Radar Risiko",
        sec: "Security Pass"
      },
      copy: "Salin",
      copied: "Tersalin",
      why: "Kenapa berisiko:",
      fix: "Saran perbaikan:",
      noData: "Belum ada data untuk bagian ini.",
      layerAll: "Semua Layer",
      sevAll: "Semua Level",
      symbols: "Simbol & Nomor Baris Asli",
      attachedRisks: "Risiko di File Ini",
      quickStart: "Panduan Cepat (Quick Start)",
      demoAccounts: "Contoh Akun Login (Demo / Seeder)",
      envVars: "Variabel Environment (.env)",
      archLayers: "Arsitektur Lapisan Sistem",
      secAudit: "Audit Keamanan (Security Guard)",
      perfAudit: "Audit Performa (Load & Post Guard)",
      apis: "Katalog Endpoint API",
      logging: "Structured Logging & Redaction",
      errMatrix: "Matriks Error: User vs Developer",
      decisions: "Log Keputusan Bisnis (BRD)",
      treeTitle: "Struktur Folder",
      expandAll: "Buka",
      collapseAll: "Tutup",
      scopeFocus: "Fokus AI & Rujukan",
      scopeAll: "Semua File",
      codeHeading: "Cuplikan Kode & Penjelasan",
      explainLabel: "Penjelasan Fungsi / Alur Logic",
      lineByLineLabel: "Penjelasan Per Baris Kode",
      modeFlow: "Mode: Flow Logic (Hemat Token)",
      modeLine: "Mode: Per Baris Kode",
      truncatedMsg: "Cuplikan diringkas pada batas tampilan. Buka file asli untuk melihat seluruh baris."
    },
    en: {
      searchPlaceholder: "Search files, risks, APIs... (/)",
      nav: {
        overview: "Overview & Setup",
        journeys: "Request Journeys",
        explorer: "Codebase Explorer",
        risks: "Bug & Risk Radar",
        audits: "Security & Perf Audit",
        ops: "Logs, Errors & Decisions"
      },
      sub: {
        overview: "System architecture, demo login accounts, and quick local setup commands.",
        journeys: "Trace real request lifecycles from UI to Database with real code excerpts and line numbers.",
        explorer: "Source code appears first followed by its explanation. Defaults to AI-authored & referenced project files.",
        risks: "Proactive watchlist of potential future bugs, security gaps, and scaling bottlenecks.",
        audits: "Security & Read/Write performance verification results plus the API catalog.",
        ops: "Correlation ID logging spec, user-vs-developer error matrix, and locked BRD decisions."
      },
      stats: {
        focusFiles: "Project Files (AI)",
        allFiles: "Total Scanned Files",
        lines: "Lines of Code",
        risks: "Risk Radar",
        sec: "Security Pass"
      },
      copy: "Copy",
      copied: "Copied",
      why: "Why it matters:",
      fix: "Recommended fix:",
      noData: "No items recorded for this section.",
      layerAll: "All Layers",
      sevAll: "All Severities",
      symbols: "Symbols & Verified Line Numbers",
      attachedRisks: "Risks in This File",
      quickStart: "Quick Start Commands",
      demoAccounts: "Demo Login Accounts (Seeder / Local)",
      envVars: "Environment Variables (.env)",
      archLayers: "System Architecture Layers",
      secAudit: "Security Audit (OWASP & Guardrails)",
      perfAudit: "Performance Audit (Load & Post Guard)",
      apis: "API Endpoint Catalog",
      logging: "Structured Logging & Redaction",
      errMatrix: "Error Matrix: User vs Developer",
      decisions: "Business Decisions Log (BRD)",
      treeTitle: "Folder Tree",
      expandAll: "Expand",
      collapseAll: "Collapse",
      scopeFocus: "AI & Referenced",
      scopeAll: "All Files",
      codeHeading: "Code Excerpts & Explanations",
      explainLabel: "Logic & Purpose",
      lineByLineLabel: "Line-by-Line Walkthrough",
      modeFlow: "Mode: Flow Logic (Token-Efficient)",
      modeLine: "Mode: Line-by-Line",
      truncatedMsg: "Excerpt capped for readability. Open the source file for full lines."
    }
  };

  // Authored consistent inline SVG icons (1.6 stroke, zero emoji/Unicode icon hacks)
  const SVG_NS = "http://www.w3.org/2000/svg";
  const ICONS = {
    overview: ["M3 10.5L12 3l9 7.5", "M5 9.5V20h14V9.5"],
    journeys: ["M4 6h6v4H4z", "M14 14h6v4h-6z", "M10 8h4v8"],
    explorer: ["M3 6a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6z"],
    risks: ["M12 3l9 16H3L12 3z", "M12 9v4", "M12 16h.01"],
    audits: ["M12 3l7 3v6c0 4.5-3 7.8-7 9-4-1.2-7-4.5-7-9V6l7-3z", "M9.5 12l1.8 1.8 3.7-3.8"],
    ops: ["M4 6h16", "M4 12h16", "M4 18h10"],
    search: ["M11 19a8 8 0 1 1 0-16 8 8 0 0 1 0 16z", "M21 21l-4.35-4.35"],
    chevRight: ["M9 6l6 6-6 6"],
    chevDown: ["M6 9l6 6 6-6"],
    folder: ["M3 6a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6z"],
    file: ["M6 3h8l4 4v14H6V3z", "M14 3v4h4"],
    copy: ["M9 9h11v11H9z", "M5 15H4V4h11v1"],
    globe: ["M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z", "M3.6 9h16.8", "M3.6 15h16.8", "M12 3c2.5 2.7 3.8 5.7 3.8 9s-1.3 6.3-3.8 9c-2.5-2.7-3.8-5.7-3.8-9s1.3-6.3 3.8-9z"],
    moon: ["M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"],
    sun: ["M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8z", "M12 2v2", "M12 20v2", "M4.93 4.93l1.41 1.41", "M17.66 17.66l1.41 1.41", "M2 12h2", "M20 12h2", "M4.93 19.07l1.41-1.41", "M17.66 6.34l1.41-1.41"]
  };

  function icon(name, size) {
    const sz = size || 14;
    const svg = document.createElementNS(SVG_NS, "svg");
    svg.setAttribute("width", String(sz));
    svg.setAttribute("height", String(sz));
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("fill", "none");
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("stroke-width", "1.7");
    svg.setAttribute("stroke-linecap", "round");
    svg.setAttribute("stroke-linejoin", "round");
    svg.style.flexShrink = "0";
    (ICONS[name] || []).forEach((d) => {
      const p = document.createElementNS(SVG_NS, "path");
      p.setAttribute("d", d);
      svg.appendChild(p);
    });
    return svg;
  }

  const FOCUS_SET = new Set(DATA.focusFiles || []);
  const AUTHORED_SET = new Set(DATA.authoredFiles || []);
  const REFERENCED_SET = new Set(DATA.referencedFiles || []);

  function collectTopFolders(files) {
    const set = new Set();
    files.forEach((f) => {
      const parts = f.path.split("/");
      if (parts.length > 1) set.add(parts[0]);
    });
    return set;
  }

  const initialFiles = (DATA.scan.files || []).filter((f) => !FOCUS_SET.size || FOCUS_SET.has(f.path));
  const defaultFile = (initialFiles.find((f) => DATA.devDocs.fileNotes && DATA.devDocs.fileNotes[f.path]) || initialFiles[0] || (DATA.scan.files || [])[0] || {}).path || "";

  let state = {
    lang: localStorage.getItem("devdocs_lang") || "id",
    theme: localStorage.getItem("devdocs_theme") || "dark",
    tab: "overview",
    search: "",
    layerFilter: "ALL",
    scopeMode: FOCUS_SET.size ? "focus" : "all",
    sevFilter: "ALL",
    selectedFile: defaultFile,
    selectedJourney: (DATA.devDocs.requestJourneys && DATA.devDocs.requestJourneys[0] && DATA.devDocs.requestJourneys[0].id) || "",
    expandedFolders: collectTopFolders(initialFiles)
  };

  function expandAncestors(filePath) {
    if (!filePath) return;
    const parts = filePath.split("/");
    let acc = "";
    for (let i = 0; i < parts.length - 1; i++) {
      acc = acc ? acc + "/" + parts[i] : parts[i];
      state.expandedFolders.add(acc);
    }
  }
  expandAncestors(state.selectedFile);

  function t(val) {
    if (val && typeof val === "object" && !Array.isArray(val)) {
      return String(val[state.lang] || val.id || val.en || "");
    }
    return String(val == null ? "" : val);
  }

  function el(tag, attrs, children) {
    const node = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach((k) => {
        if (k === "class") node.className = attrs[k];
        else if (k === "onClick") node.addEventListener("click", attrs[k]);
        else if (k === "text") node.textContent = attrs[k];
        else node.setAttribute(k, attrs[k]);
      });
    }
    if (children) {
      (Array.isArray(children) ? children : [children]).forEach((ch) => {
        if (ch == null) return;
        node.appendChild(typeof ch === "string" ? document.createTextNode(ch) : ch);
      });
    }
    return node;
  }

  function sevBadge(sev) {
    const low = String(sev || "Low").toLowerCase();
    const cls = low === "high" ? "badge-high" : low === "medium" ? "badge-medium" : "badge-low";
    return el("span", { class: "badge " + cls, text: sev || "Low" });
  }

  function statusBadge(st) {
    const up = String(st || "PASS").toUpperCase();
    const cls = up === "PASS" ? "badge-pass" : up === "FAIL" ? "badge-high" : "badge-medium";
    return el("span", { class: "badge " + cls, text: up });
  }

  function jumpToFile(filePath) {
    if (!filePath) return;
    state.selectedFile = filePath;
    state.layerFilter = "ALL";
    if (state.scopeMode === "focus" && FOCUS_SET.size && !FOCUS_SET.has(filePath)) {
      state.scopeMode = "all";
    }
    expandAncestors(filePath);
    state.tab = "explorer";
    render();
  }

  function fileLinePill(file, lines) {
    const label = lines ? file + ":L" + lines : file;
    return el("button", {
      type: "button",
      class: "line-pill",
      onClick: () => jumpToFile(file)
    }, [icon("file", 12), el("span", { text: label })]);
  }

  function copyInlineBtn(value) {
    const u = UI[state.lang];
    const btn = el("button", {
      type: "button",
      class: "copy-inline",
      text: u.copy,
      onClick: () => {
        if (navigator.clipboard) navigator.clipboard.writeText(value);
        btn.textContent = u.copied;
        setTimeout(() => { btn.textContent = u.copy; }, 1300);
      }
    });
    return btn;
  }

  function copyCmdBlock(label, cmd) {
    const u = UI[state.lang];
    const btn = el("button", {
      type: "button",
      class: "copy-btn",
      onClick: () => {
        if (navigator.clipboard) navigator.clipboard.writeText(cmd);
        btn.replaceChildren(icon("copy", 12), el("span", { text: u.copied }));
        setTimeout(() => { btn.replaceChildren(icon("copy", 12), el("span", { text: u.copy })); }, 1300);
      }
    }, [icon("copy", 12), el("span", { text: u.copy })]);
    return el("div", {}, [
      el("div", { class: "muted", style: "font-size:12.5px;font-weight:500;", text: label }),
      el("div", { class: "cmd-box" }, [el("code", { text: cmd }), btn])
    ]);
  }

  function renderCodeSnippetBox(title, rangeLabel, snippet) {
    if (!snippet || !snippet.lines || !snippet.lines.length) return null;
    const u = UI[state.lang];
    const rawCode = snippet.lines.map((l) => l.code).join("\n");
    const copyBtn = el("button", {
      type: "button",
      class: "copy-btn",
      onClick: () => {
        if (navigator.clipboard) navigator.clipboard.writeText(rawCode);
        copyBtn.replaceChildren(icon("copy", 12), el("span", { text: u.copied }));
        setTimeout(() => { copyBtn.replaceChildren(icon("copy", 12), el("span", { text: u.copy })); }, 1300);
      }
    }, [icon("copy", 12), el("span", { text: u.copy })]);

    const scroll = el("div", { class: "code-scroll" });
    snippet.lines.forEach((ln) => {
      scroll.appendChild(el("div", { class: "code-row" }, [
        el("span", { class: "code-ln", text: String(ln.n) }),
        el("span", { class: "code-txt", text: ln.code })
      ]));
    });

    const frame = el("div", { class: "code-frame" }, [
      el("div", { class: "code-header" }, [
        el("span", { class: "mono", style: "font-weight:600;", text: title + (rangeLabel ? "  (" + rangeLabel + ")" : "") }),
        copyBtn
      ]),
      scroll
    ]);
    if (snippet.truncated) {
      frame.appendChild(el("div", { class: "code-trunc", text: u.truncatedMsg }));
    }
    return frame;
  }

  function buildFolderTree(files, riskMap) {
    const root = { name: "", fullPath: "", folders: new Map(), files: [], fileCount: 0, riskCount: 0 };
    files.forEach((f) => {
      const parts = f.path.split("/");
      let node = root;
      const rCount = riskMap.get(f.path) || 0;
      node.fileCount += 1;
      node.riskCount += rCount;
      for (let i = 0; i < parts.length - 1; i++) {
        const seg = parts[i];
        const nextPath = node.fullPath ? node.fullPath + "/" + seg : seg;
        if (!node.folders.has(seg)) {
          node.folders.set(seg, { name: seg, fullPath: nextPath, folders: new Map(), files: [], fileCount: 0, riskCount: 0 });
        }
        node = node.folders.get(seg);
        node.fileCount += 1;
        node.riskCount += rCount;
      }
      node.files.push({ file: f, basename: parts[parts.length - 1], riskCount: rCount });
    });
    return root;
  }

  function collectAllFolderPaths(node, out) {
    node.folders.forEach((child) => {
      out.push(child.fullPath);
      collectAllFolderPaths(child, out);
    });
  }

  function renderTreeNode(node, forceExpand) {
    const frag = document.createDocumentFragment();

    const sortedFolders = Array.from(node.folders.values()).sort((a, b) => a.name.localeCompare(b.name));
    sortedFolders.forEach((folder) => {
      const isOpen = forceExpand || state.expandedFolders.has(folder.fullPath);
      const folderBtn = el("button", {
        type: "button",
        class: "folder-btn",
        onClick: () => {
          if (state.expandedFolders.has(folder.fullPath)) state.expandedFolders.delete(folder.fullPath);
          else state.expandedFolders.add(folder.fullPath);
          render();
        }
      }, [
        el("span", { class: "folder-left" }, [
          icon(isOpen ? "chevDown" : "chevRight", 13),
          icon("folder", 13),
          el("span", { class: "folder-name", text: folder.name + "/" })
        ]),
        el("span", { class: "folder-meta" }, [
          el("span", { text: String(folder.fileCount) }),
          folder.riskCount ? el("span", { class: "badge badge-medium", text: String(folder.riskCount) }) : null
        ])
      ]);
      frag.appendChild(folderBtn);

      if (isOpen) {
        const childrenWrap = el("div", { class: "tree-children" });
        childrenWrap.appendChild(renderTreeNode(folder, forceExpand));
        frag.appendChild(childrenWrap);
      }
    });

    const sortedFiles = node.files.slice().sort((a, b) => a.basename.localeCompare(b.basename));
    sortedFiles.forEach((entry) => {
      const f = entry.file;
      const refOnly = !AUTHORED_SET.has(f.path) && REFERENCED_SET.has(f.path);
      frag.appendChild(el("button", {
        type: "button",
        class: "file-item" + (state.selectedFile === f.path ? " active" : ""),
        title: f.path,
        onClick: () => { state.selectedFile = f.path; render(); }
      }, [
        el("span", { class: "file-item-left" }, [
          icon("file", 12),
          el("span", { class: "file-item-name", text: entry.basename })
        ]),
        el("span", { class: "file-item-right" }, [
          refOnly ? el("span", { class: "badge badge-neutral", text: "Ref" }) : null,
          entry.riskCount
            ? el("span", { class: "badge badge-medium", text: String(entry.riskCount) })
            : el("span", { class: "muted", style: "font-size:11px;", text: f.lines + "L" })
        ])
      ]));
    });

    return frag;
  }

  function renderOverview() {
    const u = UI[state.lang];
    const sum = DATA.scan.summary || {};
    const risks = DATA.risks || [];
    const secChecks = DATA.devDocs.securityAudit || [];
    const secPass = secChecks.filter((c) => String(c.status).toUpperCase() === "PASS").length;

    const root = el("div", { class: "stack-lg" });

    // Compact architectural metrics ribbon
    root.appendChild(el("div", { class: "metrics-strip" }, [
      el("div", { class: "metric-cell" }, [el("div", { class: "metric-k", text: u.stats.focusFiles }), el("div", { class: "metric-v", text: String(FOCUS_SET.size || sum.totalFiles || 0) })]),
      el("div", { class: "metric-cell" }, [el("div", { class: "metric-k", text: u.stats.allFiles }), el("div", { class: "metric-v", text: String(sum.totalFiles || 0) })]),
      el("div", { class: "metric-cell" }, [el("div", { class: "metric-k", text: u.stats.lines }), el("div", { class: "metric-v", text: Number(sum.totalLines || 0).toLocaleString() })]),
      el("div", { class: "metric-cell" }, [el("div", { class: "metric-k", text: u.stats.risks }), el("div", { class: "metric-v", text: String(risks.length) })]),
      el("div", { class: "metric-cell" }, [el("div", { class: "metric-k", text: u.stats.sec }), el("div", { class: "metric-v", text: secPass + "/" + secChecks.length })])
    ]));

    // Summary & Stack + Architecture Layers inside one clean surface separated by hairlines
    const stack = (DATA.project && DATA.project.stack) || {};
    const overviewPanel = el("div", { class: "panel" });

    overviewPanel.appendChild(el("div", { class: "section-block" }, [
      el("div", { class: "pill-row", style: "margin-bottom:10px;" }, [
        stack.tier ? el("span", { class: "badge badge-accent", text: stack.tier }) : null,
        stack.frontend ? el("span", { class: "badge badge-neutral", text: "FE: " + stack.frontend }) : null,
        stack.backend ? el("span", { class: "badge badge-neutral", text: "BE: " + stack.backend }) : null,
        stack.database ? el("span", { class: "badge badge-neutral", text: "DB: " + stack.database }) : null
      ]),
      el("p", { class: "prose", text: t(DATA.devDocs.summary || (DATA.project && DATA.project.tagline) || "") })
    ]));

    const layers = DATA.devDocs.architectureLayers || [];
    if (layers.length) {
      const tbl = el("table", { class: "data-table" }, [
        el("thead", {}, el("tr", {}, [el("th", { text: "Layer" }), el("th", { text: "Tech" }), el("th", { text: "Responsibility" }), el("th", { text: "Entry" })])),
        el("tbody", {}, layers.map((ly) =>
          el("tr", {}, [
            el("td", { style: "font-weight:600;", text: ly.layer || "" }),
            el("td", {}, el("span", { class: "badge badge-neutral", text: ly.tech || "" })),
            el("td", { class: "muted", text: t(ly.responsibility) }),
            el("td", {}, ly.entryPath ? fileLinePill(ly.entryPath, "") : el("span", { text: "-" }))
          ])
        ))
      ]);
      overviewPanel.appendChild(el("div", { class: "section-block" }, [
        el("h3", { class: "sec-h", text: u.archLayers }),
        el("div", { class: "table-wrap" }, tbl)
      ]));
    }
    root.appendChild(overviewPanel);

    // Demo Login Accounts section (directly requested for dev onboarding)
    const demo = DATA.devDocs.demoAccounts || null;
    if (demo && demo.accounts && demo.accounts.length) {
      const demoPanel = el("div", { class: "panel" });
      demoPanel.appendChild(el("h3", { class: "sec-h" }, [
        el("span", { text: u.demoAccounts }),
        demo.defaultPassword ? el("span", { class: "badge badge-neutral mono", text: "Default Password: " + demo.defaultPassword }) : null
      ]));
      if (demo.note) {
        demoPanel.appendChild(el("div", { class: "notice-bar", text: t(demo.note) }));
      }
      const dTbl = el("table", { class: "data-table" }, [
        el("thead", {}, el("tr", {}, [
          el("th", { text: "Role" }),
          el("th", { text: "Email / Login" }),
          el("th", { text: "Password" }),
          el("th", { text: state.lang === "id" ? "Skenario Uji" : "Test Scenario" })
        ])),
        el("tbody", {}, demo.accounts.map((acc) => {
          const emailVal = acc.email || acc.username || "";
          const passVal = acc.password || demo.defaultPassword || "";
          return el("tr", {}, [
            el("td", {}, el("span", { class: "badge badge-accent", text: acc.role || "" })),
            el("td", { class: "mono" }, [el("span", { text: emailVal }), emailVal ? copyInlineBtn(emailVal) : null]),
            el("td", { class: "mono" }, [el("span", { text: passVal }), passVal ? copyInlineBtn(passVal) : null]),
            el("td", { class: "muted", text: t(acc.purpose || acc.note || "") })
          ]);
        }))
      ]);
      demoPanel.appendChild(el("div", { class: "table-wrap" }, dTbl));
      root.appendChild(demoPanel);
    }

    // Quick Start & Environment Variables
    const qs = DATA.devDocs.quickStart || {};
    const cmds = qs.commands || [];
    const envs = qs.envVars || [];
    const setupGrid = el("div", { class: "grid-2" });

    const qsPanel = el("div", { class: "panel stack-md" }, [el("h3", { class: "sec-h", style: "margin-bottom:0;", text: u.quickStart })]);
    if (cmds.length) cmds.forEach((c) => qsPanel.appendChild(copyCmdBlock(t(c.label), c.cmd || "")));
    else qsPanel.appendChild(el("p", { class: "muted", text: u.noData }));
    setupGrid.appendChild(qsPanel);

    const envPanel = el("div", { class: "panel" }, [el("h3", { class: "sec-h", text: u.envVars })]);
    if (envs.length) {
      const tbl = el("table", { class: "data-table" }, [
        el("thead", {}, el("tr", {}, [el("th", { text: "Key" }), el("th", { text: "Purpose" })])),
        el("tbody", {}, envs.map((ev) =>
          el("tr", {}, [
            el("td", { class: "mono", text: ev.name + (ev.required ? " *" : "") }),
            el("td", { class: "muted", text: t(ev.purpose) })
          ])
        ))
      ]);
      envPanel.appendChild(el("div", { class: "table-wrap" }, tbl));
    } else {
      envPanel.appendChild(el("p", { class: "muted", text: u.noData }));
    }
    setupGrid.appendChild(envPanel);
    root.appendChild(setupGrid);

    return root;
  }

  function renderJourneys() {
    const u = UI[state.lang];
    const journeys = DATA.devDocs.requestJourneys || [];
    if (!journeys.length) return el("div", { class: "panel muted", text: u.noData });

    const root = el("div", { class: "stack-lg" });
    root.appendChild(el("div", { class: "pill-row" }, journeys.map((j) =>
      el("button", {
        type: "button",
        class: "filter-chip" + (state.selectedJourney === j.id ? " active" : ""),
        text: t(j.title),
        onClick: () => { state.selectedJourney = j.id; render(); }
      })
    )));

    const active = journeys.find((j) => j.id === state.selectedJourney) || journeys[0];
    const panel = el("div", { class: "panel" });
    panel.appendChild(el("div", { class: "section-block" }, [
      el("h3", { class: "sec-h", text: t(active.title) }),
      el("p", { class: "prose", text: t(active.description) })
    ]));

    const stepsWrap = el("div", { class: "section-block" });
    (active.steps || []).forEach((st, idx) => {
      const row = el("div", { class: "entry-row" }, [
        el("div", { class: "entry-head" }, [
          el("div", { class: "pill-row" }, [
            el("span", { class: "badge badge-accent", text: (idx + 1) + ". " + (st.stage || "STEP") }),
            el("strong", { text: t(st.title) })
          ]),
          st.file ? fileLinePill(st.file, st.lines || "") : null
        ])
      ]);
      // Show code snippet FIRST if available, then explanation directly below
      if (st.snippet) {
        row.appendChild(renderCodeSnippetBox(st.file || t(st.title), st.lines ? "L" + st.lines : "", st.snippet));
      }
      row.appendChild(el("div", { class: "code-explain" }, [
        el("div", { class: "code-explain-label", text: u.explainLabel }),
        el("p", { text: t(st.detail) })
      ]));
      stepsWrap.appendChild(row);
    });
    panel.appendChild(stepsWrap);
    root.appendChild(panel);
    return root;
  }

  function renderExplorer() {
    const u = UI[state.lang];
    const allFiles = DATA.scan.files || [];
    const scopedFiles = state.scopeMode === "focus" && FOCUS_SET.size
      ? allFiles.filter((f) => FOCUS_SET.has(f.path))
      : allFiles;

    const layers = ["ALL"].concat(Array.from(new Set(scopedFiles.map((f) => f.layer))));
    if (layers.indexOf(state.layerFilter) === -1) state.layerFilter = "ALL";

    const q = state.search.trim().toLowerCase();
    const filtered = scopedFiles.filter((f) => {
      if (state.layerFilter !== "ALL" && f.layer !== state.layerFilter) return false;
      if (q && !f.path.toLowerCase().includes(q)) return false;
      return true;
    });

    const riskMap = new Map();
    (DATA.risks || []).forEach((r) => {
      if (r.file) riskMap.set(r.file, (riskMap.get(r.file) || 0) + 1);
    });

    const treeRoot = buildFolderTree(filtered, riskMap);
    const root = el("div", { class: "stack-md" });

    // Top explorer controls: Focus vs All Files segmented toggle + Layer filters + Mode indicator
    const modeTag = (DATA.devDocs.explanationMode || "flow") === "line-by-line" ? u.modeLine : u.modeFlow;
    root.appendChild(el("div", { class: "explorer-controls" }, [
      el("div", { class: "pill-row" }, [
        FOCUS_SET.size ? el("div", { class: "segmented" }, [
          el("button", {
            type: "button",
            class: "seg-btn" + (state.scopeMode === "focus" ? " active" : ""),
            text: u.scopeFocus + " (" + FOCUS_SET.size + ")",
            onClick: () => { state.scopeMode = "focus"; render(); }
          }),
          el("button", {
            type: "button",
            class: "seg-btn" + (state.scopeMode === "all" ? " active" : ""),
            text: u.scopeAll + " (" + allFiles.length + ")",
            onClick: () => { state.scopeMode = "all"; render(); }
          })
        ]) : null,
        ...layers.map((ly) =>
          el("button", {
            type: "button",
            class: "filter-chip" + (state.layerFilter === ly ? " active" : ""),
            text: ly === "ALL" ? u.layerAll : ly,
            onClick: () => { state.layerFilter = ly; render(); }
          })
        )
      ]),
      el("span", { class: "badge badge-neutral", text: modeTag })
    ]));

    const grid = el("div", { class: "explorer-grid" });

    // Left panel: Collapsible Folder Tree
    const treePanel = el("div", { class: "tree-panel" });
    treePanel.appendChild(el("div", { class: "tree-toolbar" }, [
      el("strong", { style: "font-size:12.5px;", text: u.treeTitle + " (" + filtered.length + ")" }),
      el("div", { style: "display:flex;gap:5px;" }, [
        el("button", {
          type: "button",
          class: "mini-btn",
          text: u.expandAll,
          onClick: () => {
            const allPaths = [];
            collectAllFolderPaths(treeRoot, allPaths);
            state.expandedFolders = new Set(allPaths);
            render();
          }
        }),
        el("button", {
          type: "button",
          class: "mini-btn",
          text: u.collapseAll,
          onClick: () => {
            state.expandedFolders = new Set();
            render();
          }
        })
      ])
    ]));

    const treeBody = el("div", { class: "file-tree" });
    if (!filtered.length) {
      treeBody.appendChild(el("div", { class: "muted", style: "padding:8px;", text: u.noData }));
    } else {
      treeBody.appendChild(renderTreeNode(treeRoot, Boolean(q)));
    }
    treePanel.appendChild(treeBody);
    grid.appendChild(treePanel);

    // Right panel: File Details (Code FIRST -> Explanation -> Symbols -> Risks)
    const current = filtered.find((f) => f.path === state.selectedFile) || allFiles.find((f) => f.path === state.selectedFile) || filtered[0];
    const detailPanel = el("div", { class: "panel" });
    if (!current) {
      detailPanel.appendChild(el("div", { class: "muted", text: u.noData }));
    } else {
      const note = (DATA.devDocs.fileNotes && DATA.devDocs.fileNotes[current.path]) || null;
      const isAuthored = AUTHORED_SET.has(current.path);
      const isRefOnly = !isAuthored && REFERENCED_SET.has(current.path);

      detailPanel.appendChild(el("div", { class: "section-block" }, [
        el("div", { class: "pill-row", style: "margin-bottom:8px;" }, [
          el("span", { class: "badge badge-accent", text: current.layer }),
          el("span", { class: "badge badge-neutral", text: current.language }),
          el("span", { class: "badge badge-neutral", text: current.lines + " lines" }),
          isAuthored ? el("span", { class: "badge badge-pass", text: "AI / Project" }) : null,
          isRefOnly ? el("span", { class: "badge badge-neutral", text: "Referenced" }) : null
        ]),
        el("h2", { class: "mono", style: "font-size:17px;margin:0 0 6px;font-weight:700;", text: current.path }),
        note && note.role ? el("p", { class: "prose", text: t(note.role) }) : null
      ]));

      // 1) Bundled Flow Logic Highlights: REAL CODE FIRST, then Explanation directly below
      if (note && note.keyHighlights && note.keyHighlights.length) {
        const hlSec = el("div", { class: "section-block" }, [
          el("h3", { class: "sec-h", text: u.codeHeading })
        ]);
        note.keyHighlights.forEach((h) => {
          const row = el("div", { class: "entry-row" });
          const snipBox = renderCodeSnippetBox(h.symbol || current.path, h.lines ? "L" + h.lines : "", h.snippet);
          if (snipBox) {
            row.appendChild(snipBox);
          } else {
            row.appendChild(el("div", { class: "entry-head" }, [
              el("strong", { class: "mono", text: h.symbol || "" }),
              el("span", { class: "badge badge-neutral mono", text: "L" + (h.lines || "?") })
            ]));
          }

          const explainBox = el("div", { class: "code-explain" }, [
            el("div", { class: "code-explain-label", text: u.explainLabel + (h.symbol ? " — " + h.symbol : "") }),
            el("p", { text: t(h.note) })
          ]);
          if (h.flowSteps && h.flowSteps.length) {
            explainBox.appendChild(el("ul", {}, h.flowSteps.map((st) => el("li", { text: t(st) }))));
          }
          row.appendChild(explainBox);
          hlSec.appendChild(row);
        });
        detailPanel.appendChild(hlSec);
      }

      // 2) Optional Line-by-Line Annotated Walkthrough (Mode 2)
      if (note && note.lineNotes && note.lineNotes.length) {
        const lblSec = el("div", { class: "section-block" }, [
          el("h3", { class: "sec-h", text: u.lineByLineLabel })
        ]);
        const tbl = el("table", { class: "lbl-table" }, [
          el("tbody", {}, note.lineNotes.map((ln) => {
            const codeText = ln.snippet && ln.snippet.lines
              ? ln.snippet.lines.map((x) => String(x.n).padStart(3, " ") + " | " + x.code).join("\n")
              : "L" + (ln.line || ln.lines || "?");
            return el("tr", {}, [
              el("td", { class: "lbl-code-cell", text: codeText }),
              el("td", { class: "lbl-note-cell", text: t(ln.note) })
            ]);
          }))
        ]);
        lblSec.appendChild(el("div", { class: "code-frame" }, el("div", { class: "table-wrap" }, tbl)));
        detailPanel.appendChild(lblSec);
      }

      // 3) Verified Symbols Table from read-only scanner
      const syms = current.symbols || [];
      const symSec = el("div", { class: "section-block" }, [el("h3", { class: "sec-h", text: u.symbols })]);
      if (syms.length) {
        const tbl = el("table", { class: "data-table" }, [
          el("thead", {}, el("tr", {}, [el("th", { text: "Kind" }), el("th", { text: "Symbol" }), el("th", { text: "Lines" })])),
          el("tbody", {}, syms.map((s) =>
            el("tr", {}, [
              el("td", {}, el("span", { class: "badge badge-neutral", text: s.kind })),
              el("td", { class: "mono", text: s.name }),
              el("td", { class: "mono muted", text: "L" + s.line + (s.endLine && s.endLine > s.line ? "-L" + s.endLine : "") })
            ])
          ))
        ]);
        symSec.appendChild(el("div", { class: "table-wrap" }, tbl));
      } else {
        symSec.appendChild(el("p", { class: "muted", text: u.noData }));
      }
      detailPanel.appendChild(symSec);

      // 4) Attached Risks for this file (flat rows, zero nested cards)
      const fRisks = (DATA.risks || []).filter((r) => r.file === current.path);
      if (fRisks.length) {
        const rSec = el("div", { class: "section-block" }, [el("h3", { class: "sec-h", text: u.attachedRisks })]);
        fRisks.forEach((r) => {
          rSec.appendChild(el("div", { class: "entry-row" }, [
            el("div", { class: "pill-row", style: "margin-bottom:6px;" }, [
              sevBadge(r.severity),
              el("span", { class: "badge badge-neutral", text: r.category || "Risk" }),
              el("span", { class: "badge badge-neutral mono", text: "L" + (r.lines || "?") })
            ]),
            el("strong", { text: t(r.title) }),
            el("p", { class: "muted", style: "margin:4px 0;", text: t(r.why) }),
            el("p", { style: "margin:4px 0 0;", text: u.fix + " " + t(r.mitigation) })
          ]));
        });
        detailPanel.appendChild(rSec);
      }
    }

    grid.appendChild(detailPanel);
    root.appendChild(grid);
    return root;
  }

  function renderRisks() {
    const u = UI[state.lang];
    const q = state.search.trim().toLowerCase();
    const risks = (DATA.risks || []).filter((r) => {
      if (state.sevFilter !== "ALL" && r.severity !== state.sevFilter) return false;
      if (q) {
        const hay = (t(r.title) + " " + t(r.why) + " " + (r.file || "") + " " + (r.category || "")).toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    const root = el("div", { class: "stack-md" });
    root.appendChild(el("div", { class: "pill-row" }, ["ALL", "High", "Medium", "Low"].map((sv) =>
      el("button", {
        type: "button",
        class: "filter-chip" + (state.sevFilter === sv ? " active" : ""),
        text: sv === "ALL" ? u.sevAll : sv,
        onClick: () => { state.sevFilter = sv; render(); }
      })
    )));

    const panel = el("div", { class: "panel" });
    if (!risks.length) {
      panel.appendChild(el("div", { class: "muted", text: u.noData }));
    } else {
      risks.forEach((r) => {
        panel.appendChild(el("div", { class: "entry-row" }, [
          el("div", { class: "entry-head" }, [
            el("div", { class: "pill-row" }, [
              sevBadge(r.severity),
              el("span", { class: "badge badge-neutral", text: r.category || "Bug" }),
              r.source ? el("span", { class: "badge badge-neutral", text: r.source }) : null
            ]),
            r.file ? fileLinePill(r.file, r.lines || "") : null
          ]),
          el("div", { style: "font-weight:600;font-size:14.5px;margin-bottom:5px;", text: t(r.title) }),
          r.excerpt ? el("div", { class: "cmd-box", style: "margin-bottom:8px;" }, el("code", { text: r.excerpt })) : null,
          el("p", { class: "muted", style: "margin:4px 0;max-width:74ch;", text: u.why + " " + t(r.why) }),
          el("p", { style: "margin:4px 0 0;max-width:74ch;", text: u.fix + " " + t(r.mitigation) })
        ]));
      });
    }
    root.appendChild(panel);
    return root;
  }

  function renderAudits() {
    const u = UI[state.lang];
    const root = el("div", { class: "stack-lg" });

    function auditPanel(titleText, items) {
      const panel = el("div", { class: "panel" }, [el("h3", { class: "sec-h", text: titleText })]);
      if (!items || !items.length) {
        panel.appendChild(el("p", { class: "muted", text: u.noData }));
        return panel;
      }
      const tbl = el("table", { class: "data-table" }, [
        el("thead", {}, el("tr", {}, [el("th", { text: "Check" }), el("th", { text: "Status" }), el("th", { text: "Evidence" })])),
        el("tbody", {}, items.map((it) => {
          const ev = String(it.evidence || "");
          const match = ev.match(/^([A-Za-z0-9_.\-/]+\.[A-Za-z0-9]{1,8})(?::L?(\d+(?:-\d+)?))?$/);
          const evNode = match && (DATA.scan.files || []).some((f) => f.path === match[1])
            ? fileLinePill(match[1], match[2] || "")
            : el("span", { class: "mono muted", text: ev || "-" });
          return el("tr", {}, [
            el("td", { text: t(it.check) }),
            el("td", {}, statusBadge(it.status)),
            el("td", {}, evNode)
          ]);
        }))
      ]);
      panel.appendChild(el("div", { class: "table-wrap" }, tbl));
      return panel;
    }

    root.appendChild(el("div", { class: "grid-2" }, [
      auditPanel(u.secAudit, DATA.devDocs.securityAudit),
      auditPanel(u.perfAudit, DATA.devDocs.performanceAudit)
    ]));

    const apis = DATA.devDocs.apiEndpoints || [];
    const apiPanel = el("div", { class: "panel" }, [el("h3", { class: "sec-h", text: u.apis })]);
    if (apis.length) {
      const tbl = el("table", { class: "data-table" }, [
        el("thead", {}, el("tr", {}, [el("th", { text: "Method" }), el("th", { text: "Path" }), el("th", { text: "Auth" }), el("th", { text: "Summary" }), el("th", { text: "Source" })])),
        el("tbody", {}, apis.map((ep) =>
          el("tr", {}, [
            el("td", {}, el("span", { class: "badge badge-accent", text: ep.method || "GET" })),
            el("td", { class: "mono", text: ep.path || "" }),
            el("td", { class: "muted", text: ep.auth || "-" }),
            el("td", { text: t(ep.summary) }),
            el("td", {}, ep.file ? fileLinePill(ep.file, ep.lines || "") : el("span", { text: "-" }))
          ])
        ))
      ]);
      apiPanel.appendChild(el("div", { class: "table-wrap" }, tbl));
    } else {
      apiPanel.appendChild(el("p", { class: "muted", text: u.noData }));
    }
    root.appendChild(apiPanel);
    return root;
  }

  function renderOps() {
    const u = UI[state.lang];
    const root = el("div", { class: "stack-lg" });
    const logSpec = DATA.devDocs.loggingAndErrors || {};

    const logPanel = el("div", { class: "panel" }, [
      el("h3", { class: "sec-h", text: u.logging }),
      el("div", { class: "pill-row", style: "margin-bottom:12px;" }, [
        el("span", { class: "badge badge-accent", text: "Format: " + (logSpec.format || "Structured JSON") }),
        el("span", { class: "badge badge-neutral", text: "Correlation Header: " + (logSpec.correlationHeader || "X-Request-Id") })
      ]),
      el("div", { class: "muted", style: "font-size:12.5px;margin-bottom:6px;", text: "Redacted Fields ([REDACTED]):" }),
      el("div", { class: "pill-row" }, (logSpec.redactedFields || []).map((f) => el("span", { class: "badge badge-high mono", text: f })))
    ]);
    root.appendChild(logPanel);

    const errCodes = logSpec.errorCodes || [];
    const errPanel = el("div", { class: "panel" }, [el("h3", { class: "sec-h", text: u.errMatrix })]);
    if (errCodes.length) {
      const tbl = el("table", { class: "data-table" }, [
        el("thead", {}, el("tr", {}, [el("th", { text: "Code" }), el("th", { text: "HTTP" }), el("th", { text: "User Notification" }), el("th", { text: "Developer Action" })])),
        el("tbody", {}, errCodes.map((e) =>
          el("tr", {}, [
            el("td", { class: "mono", text: e.code || "" }),
            el("td", {}, el("span", { class: "badge badge-neutral", text: String(e.httpStatus || 500) })),
            el("td", { text: t(e.userMessage) }),
            el("td", { class: "muted", text: t(e.devAction) })
          ])
        ))
      ]);
      errPanel.appendChild(el("div", { class: "table-wrap" }, tbl));
    } else {
      errPanel.appendChild(el("p", { class: "muted", text: u.noData }));
    }
    root.appendChild(errPanel);

    const decs = DATA.devDocs.businessDecisions || [];
    const decPanel = el("div", { class: "panel" }, [el("h3", { class: "sec-h", text: u.decisions })]);
    if (decs.length) {
      const tbl = el("table", { class: "data-table" }, [
        el("thead", {}, el("tr", {}, [el("th", { text: "Topic" }), el("th", { text: "Approved Decision" }), el("th", { text: "Source" })])),
        el("tbody", {}, decs.map((d) =>
          el("tr", {}, [
            el("td", { style: "font-weight:600;", text: t(d.topic) }),
            el("td", { text: t(d.decision) }),
            el("td", { class: "mono muted", text: d.source || "docs/brd-clarified.md" })
          ])
        ))
      ]);
      decPanel.appendChild(el("div", { class: "table-wrap" }, tbl));
    } else {
      decPanel.appendChild(el("p", { class: "muted", text: u.noData }));
    }
    root.appendChild(decPanel);

    return root;
  }

  function render() {
    document.documentElement.setAttribute("data-theme", state.theme);
    document.documentElement.setAttribute("lang", state.lang);
    localStorage.setItem("devdocs_lang", state.lang);
    localStorage.setItem("devdocs_theme", state.theme);

    const u = UI[state.lang];
    document.getElementById("brandName").textContent = (DATA.project && DATA.project.name) || "Project";
    document.getElementById("brandMeta").textContent = "v" + ((DATA.project && DATA.project.version) || "1.0.0") + " · " + ((DATA.project && DATA.project.generatedAt) || "");

    const langBtn = document.getElementById("langBtn");
    langBtn.replaceChildren(icon("globe", 13), el("span", { text: state.lang === "id" ? "ID" : "EN" }));
    const themeBtn = document.getElementById("themeBtn");
    themeBtn.replaceChildren(icon(state.theme === "dark" ? "moon" : "sun", 13), el("span", { text: state.theme === "dark" ? "Dark" : "Light" }));

    document.getElementById("searchIconSlot").replaceChildren(icon("search", 14));
    document.getElementById("searchInput").placeholder = u.searchPlaceholder;
    document.getElementById("viewTitle").textContent = u.nav[state.tab];
    document.getElementById("viewSub").textContent = u.sub[state.tab];

    const nav = document.getElementById("navMenu");
    nav.replaceChildren();
    const tabs = ["overview", "journeys", "explorer", "risks", "audits", "ops"];
    tabs.forEach((tb) => {
      const countBadge = tb === "risks" && DATA.risks.length
        ? el("span", { class: "badge badge-medium", text: String(DATA.risks.length) })
        : null;
      nav.appendChild(el("button", {
        type: "button",
        class: "nav-btn" + (state.tab === tb ? " active" : ""),
        onClick: () => { state.tab = tb; render(); }
      }, [
        el("span", { class: "nav-btn-left" }, [icon(tb, 15), el("span", { text: u.nav[tb] })]),
        countBadge
      ]));
    });

    const root = document.getElementById("contentRoot");
    root.replaceChildren();
    if (state.tab === "overview") root.appendChild(renderOverview());
    else if (state.tab === "journeys") root.appendChild(renderJourneys());
    else if (state.tab === "explorer") root.appendChild(renderExplorer());
    else if (state.tab === "risks") root.appendChild(renderRisks());
    else if (state.tab === "audits") root.appendChild(renderAudits());
    else if (state.tab === "ops") root.appendChild(renderOps());
  }

  document.getElementById("langBtn").addEventListener("click", () => {
    state.lang = state.lang === "id" ? "en" : "id";
    render();
  });
  document.getElementById("themeBtn").addEventListener("click", () => {
    state.theme = state.theme === "dark" ? "light" : "dark";
    render();
  });
  document.getElementById("searchInput").addEventListener("input", (e) => {
    state.search = e.target.value;
    if (state.tab !== "explorer" && state.tab !== "risks" && state.search.trim()) {
      state.tab = "explorer";
    }
    render();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "/" && document.activeElement !== document.getElementById("searchInput")) {
      e.preventDefault();
      document.getElementById("searchInput").focus();
    }
  });

  render();
})();
</script>
</body>
</html>
"""


def build_html(
    manifest: dict[str, Any],
    scan_report: dict[str, Any],
    out_path: Path,
    project_root: Path | None = None,
) -> None:
    project = manifest.get("project", {})
    raw_dev_docs = manifest.get("devDocs", {})
    dev_docs = enrich_dev_docs_with_snippets(raw_dev_docs, project_root)
    merged_risks = merge_risks(dev_docs.get("bugRiskRadar", []), scan_report.get("staticRisks", []))
    files = scan_report.get("files", [])

    authored, referenced = compute_focus_metadata(files, dev_docs, merged_risks)
    focus_files = sorted(authored | referenced)

    payload = {
        "project": project,
        "devDocs": dev_docs,
        "scan": {
            "scannedAt": scan_report.get("scannedAt", ""),
            "summary": scan_report.get("summary", {}),
            "files": files,
        },
        "risks": merged_risks,
        "authoredFiles": sorted(authored),
        "referencedFiles": sorted(referenced),
        "focusFiles": focus_files,
    }

    safe_title = html.escape(f"{project.get('name', 'Project')} — Developer Documentation", quote=True)
    html_out = HTML_TEMPLATE.replace("__PAGE_TITLE__", safe_title).replace("__PAYLOAD_JSON__", safe_json_for_script(payload))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_out, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate anti-slop interactive bilingual XSS-safe Developer Documentation (.html)."
    )
    parser.add_argument("--manifest", required=True, help="Path to .docs-manifest.json")
    parser.add_argument("--scan", required=True, help="Path to .scan-report.json from scan_codebase.py")
    parser.add_argument("--out", required=True, help="Output .html file path")
    parser.add_argument(
        "--root",
        default=None,
        help="Project root for read-only source snippet slicing (auto-inferred from manifest path if omitted)",
    )
    args = parser.parse_args()

    manifest_path = Path(args.manifest).resolve()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    scan_report = json.loads(Path(args.scan).resolve().read_text(encoding="utf-8"))

    if args.root:
        proj_root = Path(args.root).resolve()
    else:
        proj_root = manifest_path.parent.parent if manifest_path.parent.name.lower() == "docs" else manifest_path.parent

    out_path = Path(args.out).resolve()
    build_html(manifest, scan_report, out_path, project_root=proj_root)
    print(f"Generated Interactive Dev Docs (v2.0) -> {out_path} ({out_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
