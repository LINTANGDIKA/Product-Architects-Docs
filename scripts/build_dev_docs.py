#!/usr/bin/env python3
"""
Interactive, Bilingual (ID/EN), Dark/Light Developer Documentation HTML Generator (v1.2).

Upgrades in v1.2:
- Hierarchical collapsible Folder Tree in Codebase Explorer (like an IDE tree)
  with Expand All / Collapse All, per-folder file & risk counts, and automatic
  ancestor expansion when searching or jumping from Journeys/Risks/APIs.
- Overflow-safe CSS for deep nested file paths on desktop & mobile.

Security guarantees:
- Python standard library only (zero external runtime dependencies).
- Self-contained offline HTML (no external CDN scripts that could leak repo metadata).
- Strictly XSS-safe:
  1. Static HTML text is escaped with html.escape().
  2. Embedded JSON escapes <, >, &, U+2028, and U+2029 so </script> breakout is impossible.
  3. Client-side JS renders ALL data exclusively via textContent (never raw innerHTML).
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
from typing import Any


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


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="id" data-theme="dark">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>__PAGE_TITLE__</title>
<style>
  :root {
    --bg: #f8fafc;
    --surface: #ffffff;
    --surface-2: #f1f5f9;
    --border: #e2e8f0;
    --text: #0f172a;
    --muted: #475569;
    --accent: #0d9488;
    --accent-soft: rgba(13, 148, 136, 0.12);
    --high: #dc2626;
    --high-soft: rgba(220, 38, 38, 0.12);
    --med: #d97706;
    --med-soft: rgba(217, 119, 6, 0.14);
    --low: #2563eb;
    --low-soft: rgba(37, 99, 235, 0.12);
    --pass: #16a34a;
    --pass-soft: rgba(22, 163, 74, 0.12);
    --code-bg: #0f172a;
    --code-text: #e2e8f0;
    --shadow: 0 1px 3px rgba(15, 23, 42, 0.06);
  }
  [data-theme="dark"] {
    --bg: #0b1120;
    --surface: #111827;
    --surface-2: #1e293b;
    --border: #273449;
    --text: #f1f5f9;
    --muted: #94a3b8;
    --accent: #2dd4bf;
    --accent-soft: rgba(45, 212, 191, 0.14);
    --high: #f87171;
    --high-soft: rgba(248, 113, 113, 0.14);
    --med: #fbbf24;
    --med-soft: rgba(251, 191, 36, 0.14);
    --low: #60a5fa;
    --low-soft: rgba(96, 165, 250, 0.14);
    --pass: #4ade80;
    --pass-soft: rgba(74, 222, 128, 0.14);
    --code-bg: #060b16;
    --code-text: #e2e8f0;
    --shadow: 0 2px 10px rgba(0, 0, 0, 0.35);
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.55;
  }
  .layout {
    display: grid;
    grid-template-columns: 260px 1fr;
    min-height: 100vh;
  }
  .sidebar {
    background: var(--surface);
    border-right: 1px solid var(--border);
    padding: 20px 16px;
    position: sticky;
    top: 0;
    height: 100vh;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }
  .brand {
    padding-bottom: 14px;
    border-bottom: 1px solid var(--border);
  }
  .brand-kicker {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--accent);
  }
  .brand-title {
    font-size: 18px;
    font-weight: 700;
    margin: 4px 0 2px;
  }
  .brand-meta {
    font-size: 12px;
    color: var(--muted);
  }
  .controls {
    display: flex;
    gap: 8px;
  }
  .btn-toggle {
    flex: 1;
    border: 1px solid var(--border);
    background: var(--surface-2);
    color: var(--text);
    padding: 7px 10px;
    border-radius: 8px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: border-color 0.15s, background 0.15s;
  }
  .btn-toggle:hover {
    border-color: var(--accent);
  }
  .nav {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .nav-btn {
    text-align: left;
    border: 1px solid transparent;
    background: transparent;
    color: var(--muted);
    padding: 9px 12px;
    border-radius: 8px;
    font-size: 13.5px;
    font-weight: 600;
    cursor: pointer;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .nav-btn:hover {
    background: var(--surface-2);
    color: var(--text);
  }
  .nav-btn.active {
    background: var(--accent-soft);
    color: var(--accent);
    border-color: rgba(45, 212, 191, 0.25);
  }
  .badge {
    display: inline-flex;
    align-items: center;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.02em;
  }
  .badge-high { background: var(--high-soft); color: var(--high); }
  .badge-medium { background: var(--med-soft); color: var(--med); }
  .badge-low { background: var(--low-soft); color: var(--low); }
  .badge-pass { background: var(--pass-soft); color: var(--pass); }
  .badge-accent { background: var(--accent-soft); color: var(--accent); }
  .badge-neutral { background: var(--surface-2); color: var(--muted); border: 1px solid var(--border); }

  .main {
    padding: 28px 36px 60px;
    max-width: 1240px;
    width: 100%;
  }
  .topbar {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 24px;
  }
  .search-input {
    width: 320px;
    max-width: 100%;
    padding: 9px 14px;
    border-radius: 10px;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--text);
    font-size: 13.5px;
  }
  .search-input:focus {
    outline: 2px solid var(--accent);
    outline-offset: 1px;
  }
  .stats-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
    gap: 14px;
    margin-bottom: 24px;
  }
  .stat-card, .card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 18px;
    box-shadow: var(--shadow);
  }
  .stat-label {
    font-size: 12px;
    color: var(--muted);
    font-weight: 600;
  }
  .stat-val {
    font-size: 26px;
    font-weight: 800;
    margin-top: 4px;
    font-variant-numeric: tabular-nums;
  }
  .section-title {
    font-size: 20px;
    font-weight: 700;
    margin: 0 0 6px;
  }
  .section-sub {
    color: var(--muted);
    margin: 0 0 18px;
    font-size: 14px;
  }
  .grid-2 {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
    gap: 16px;
    margin-bottom: 20px;
  }
  .cmd-box {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    background: var(--code-bg);
    color: var(--code-text);
    padding: 10px 14px;
    border-radius: 8px;
    font-family: Consolas, "Cascadia Code", monospace;
    font-size: 12.5px;
    margin-top: 6px;
    overflow-x: auto;
  }
  .copy-btn {
    border: 1px solid #334155;
    background: #1e293b;
    color: #e2e8f0;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 11px;
    cursor: pointer;
    flex-shrink: 0;
  }
  .copy-btn:hover { border-color: var(--accent); color: var(--accent); }
  .line-pill {
    display: inline-flex;
    align-items: center;
    font-family: Consolas, monospace;
    font-size: 12px;
    background: var(--surface-2);
    border: 1px solid var(--border);
    color: var(--accent);
    padding: 2px 8px;
    border-radius: 6px;
    cursor: pointer;
    max-width: 100%;
    text-align: left;
    overflow-wrap: anywhere;
  }
  .line-pill:hover { border-color: var(--accent); }
  .pill-row {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 16px;
    align-items: center;
  }
  .filter-chip {
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--muted);
    padding: 6px 12px;
    border-radius: 999px;
    font-size: 12.5px;
    font-weight: 600;
    cursor: pointer;
  }
  .filter-chip.active {
    background: var(--accent-soft);
    color: var(--accent);
    border-color: var(--accent);
  }
  .explorer-grid {
    display: grid;
    grid-template-columns: 350px 1fr;
    gap: 16px;
    align-items: start;
  }
  .tree-card {
    padding: 14px;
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
  .tree-actions {
    display: flex;
    gap: 6px;
  }
  .mini-btn {
    border: 1px solid var(--border);
    background: var(--surface-2);
    color: var(--muted);
    padding: 3px 8px;
    border-radius: 6px;
    font-size: 11px;
    font-weight: 600;
    cursor: pointer;
  }
  .mini-btn:hover { color: var(--text); border-color: var(--accent); }
  .file-tree {
    max-height: 68vh;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .tree-children {
    margin-left: 12px;
    padding-left: 8px;
    border-left: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .folder-btn {
    width: 100%;
    text-align: left;
    border: 1px solid transparent;
    background: transparent;
    color: var(--text);
    padding: 6px 8px;
    border-radius: 7px;
    cursor: pointer;
    font-size: 12.5px;
    font-weight: 600;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 6px;
  }
  .folder-btn:hover { background: var(--surface-2); }
  .folder-left {
    display: flex;
    align-items: center;
    gap: 6px;
    min-width: 0;
  }
  .folder-name {
    font-family: Consolas, "Cascadia Code", monospace;
    overflow-wrap: anywhere;
  }
  .folder-chevron {
    color: var(--accent);
    font-size: 11px;
    width: 12px;
    display: inline-block;
    flex-shrink: 0;
  }
  .folder-meta {
    display: flex;
    align-items: center;
    gap: 5px;
    flex-shrink: 0;
    font-size: 11px;
    color: var(--muted);
  }
  .file-item {
    width: 100%;
    text-align: left;
    border: 1px solid transparent;
    background: transparent;
    color: var(--text);
    padding: 6px 8px;
    border-radius: 7px;
    cursor: pointer;
    font-size: 12.5px;
    font-family: Consolas, "Cascadia Code", monospace;
    display: flex;
    justify-content: space-between;
    gap: 8px;
    align-items: center;
  }
  .file-item span:first-child { min-width: 0; overflow-wrap: anywhere; }
  .file-item span:last-child { flex-shrink: 0; }
  .file-item:hover { background: var(--surface-2); }
  .file-item.active {
    background: var(--accent-soft);
    border-color: var(--accent);
    color: var(--accent);
  }
  .journey-steps {
    display: flex;
    flex-direction: column;
    gap: 12px;
    position: relative;
  }
  .step-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-left: 4px solid var(--accent);
    border-radius: 10px;
    padding: 14px 16px;
  }
  .risk-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px;
    margin-bottom: 12px;
  }
  .table-wrap { overflow-x: auto; }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
  }
  th, td {
    text-align: left;
    padding: 10px 12px;
    border-bottom: 1px solid var(--border);
    vertical-align: top;
  }
  th {
    color: var(--muted);
    font-size: 11.5px;
    text-transform: uppercase;
    letter-spacing: 0.05em;
  }
  .mono { font-family: Consolas, "Cascadia Code", monospace; font-size: 12.5px; }
  td.mono, h2.mono { overflow-wrap: anywhere; }
  .muted { color: var(--muted); }
  .stack-gap { display: flex; flex-direction: column; gap: 14px; }
  .layout > *, .grid-2 > *, .explorer-grid > *, .stack-gap > * { min-width: 0; }
  @media (max-width: 920px) {
    .layout { grid-template-columns: 1fr; }
    .sidebar { position: static; height: auto; border-right: none; border-bottom: 1px solid var(--border); }
    .explorer-grid, .grid-2 { grid-template-columns: minmax(0, 1fr); }
    .table-wrap table { min-width: 560px; }
    .main { padding: 20px 16px 48px; }
  }
</style>
</head>
<body>
<div class="layout">
  <aside class="sidebar">
    <div class="brand">
      <div class="brand-kicker" id="kickerText">Developer Docs</div>
      <div class="brand-title" id="brandName"></div>
      <div class="brand-meta" id="brandMeta"></div>
    </div>
    <div class="controls">
      <button class="btn-toggle" id="langBtn" type="button">ID / EN</button>
      <button class="btn-toggle" id="themeBtn" type="button">Dark / Light</button>
    </div>
    <nav class="nav" id="navMenu"></nav>
  </aside>
  <main class="main">
    <div class="topbar">
      <div>
        <h1 class="section-title" id="viewTitle"></h1>
        <p class="section-sub" id="viewSub"></p>
      </div>
      <input class="search-input" id="searchInput" type="search" placeholder="Search files, risks, APIs... (/)" />
    </div>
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
      kicker: "Dokumentasi Developer",
      searchPlaceholder: "Cari file, risiko bug, API... (/)",
      nav: {
        overview: "Ringkasan & Setup",
        journeys: "Alur Request (Story)",
        explorer: "Jelajah Kode (FE & BE)",
        risks: "Radar Bug & Risiko",
        audits: "Audit Security & Perf",
        ops: "Log, Error & Keputusan"
      },
      sub: {
        overview: "Peta arsitektur, stack teknologi, dan panduan cepat menjalankan proyek.",
        journeys: "Ikuti perjalanan data dari UI sampai Database lengkap dengan nomor baris kode.",
        explorer: "Buka folder untuk melihat daftar file, peran modul, simbol bernomor baris asli, dan risikonya.",
        risks: "Daftar potensi bug, celah keamanan, dan bottleneck performa di masa depan.",
        audits: "Hasil verifikasi keamanan, performa load/post data, serta katalog endpoint API.",
        ops: "Panduan Correlation ID, daftar kode error user vs developer, dan keputusan bisnis BRD."
      },
      stats: { files: "Total File", lines: "Total Baris Kode", risks: "Item Radar Risiko", high: "Risiko High", sec: "Cek Security Pass" },
      copy: "Salin",
      copied: "Tersalin!",
      why: "Kenapa berisiko:",
      fix: "Saran perbaikan:",
      noData: "Belum ada data untuk bagian ini.",
      layerAll: "Semua",
      sevAll: "Semua Level",
      symbols: "Simbol & Nomor Baris Asli",
      attachedRisks: "Risiko di File Ini",
      quickStart: "Panduan Cepat (Quick Start)",
      envVars: "Variabel Environment (.env)",
      archLayers: "Arsitektur Lapisan Sistem",
      secAudit: "Audit Keamanan (Security Guard)",
      perfAudit: "Audit Performa (Load & Post Guard)",
      apis: "Katalog Endpoint API",
      logging: "Structured Logging & Redaction",
      errMatrix: "Matriks Error: User vs Developer",
      decisions: "Log Keputusan Bisnis (BRD Clarified)",
      treeTitle: "Struktur Folder",
      expandAll: "Buka Semua",
      collapseAll: "Tutup Semua"
    },
    en: {
      kicker: "Developer Docs",
      searchPlaceholder: "Search files, bug risks, APIs... (/)",
      nav: {
        overview: "Overview & Quick Start",
        journeys: "Request Journeys",
        explorer: "Codebase Explorer",
        risks: "Bug & Risk Radar",
        audits: "Security & Perf Audit",
        ops: "Logs, Errors & Decisions"
      },
      sub: {
        overview: "Architecture map, technology stack, and quick local setup guide.",
        journeys: "Follow real request lifecycles from UI to Database with exact source line numbers.",
        explorer: "Browse folders to inspect each file's role, verified symbol line numbers, and attached risks.",
        risks: "Proactive watchlist of potential future bugs, security gaps, and scaling bottlenecks.",
        audits: "Security & Read/Write performance verification results plus the API catalog.",
        ops: "Correlation ID logging spec, user-vs-developer error matrix, and BRD business decisions."
      },
      stats: { files: "Total Files", lines: "Lines of Code", risks: "Risk Radar Items", high: "High Risks", sec: "Security Checks Passed" },
      copy: "Copy",
      copied: "Copied!",
      why: "Why it matters:",
      fix: "Recommended fix:",
      noData: "No items recorded for this section.",
      layerAll: "All",
      sevAll: "All Severities",
      symbols: "Symbols & Verified Line Numbers",
      attachedRisks: "Risks in This File",
      quickStart: "Quick Start Commands",
      envVars: "Environment Variables (.env)",
      archLayers: "System Architecture Layers",
      secAudit: "Security Audit (OWASP & Guardrails)",
      perfAudit: "Performance Audit (Load & Post Guard)",
      apis: "API Endpoint Catalog",
      logging: "Structured Logging & Redaction",
      errMatrix: "Error Matrix: User vs Developer",
      decisions: "Business Decisions Log (BRD Clarified)",
      treeTitle: "Folder Tree",
      expandAll: "Expand All",
      collapseAll: "Collapse All"
    }
  };

  function collectTopFolders(files) {
    const set = new Set();
    files.forEach((f) => {
      const parts = f.path.split("/");
      if (parts.length > 1) set.add(parts[0]);
    });
    return set;
  }

  let state = {
    lang: localStorage.getItem("devdocs_lang") || "id",
    theme: localStorage.getItem("devdocs_theme") || "dark",
    tab: "overview",
    search: "",
    layerFilter: "ALL",
    sevFilter: "ALL",
    selectedFile: (DATA.scan.files && DATA.scan.files[0] && DATA.scan.files[0].path) || "",
    selectedJourney: (DATA.devDocs.requestJourneys && DATA.devDocs.requestJourneys[0] && DATA.devDocs.requestJourneys[0].id) || "",
    expandedFolders: collectTopFolders(DATA.scan.files || [])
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
    expandAncestors(filePath);
    state.tab = "explorer";
    render();
  }

  function fileLinePill(file, lines) {
    const label = lines ? file + ":L" + lines : file;
    return el("button", {
      type: "button",
      class: "line-pill",
      text: label,
      onClick: () => jumpToFile(file)
    });
  }

  function copyCmdBlock(label, cmd) {
    const btn = el("button", {
      type: "button",
      class: "copy-btn",
      text: UI[state.lang].copy,
      onClick: () => {
        if (navigator.clipboard) navigator.clipboard.writeText(cmd);
        btn.textContent = UI[state.lang].copied;
        setTimeout(() => { btn.textContent = UI[state.lang].copy; }, 1400);
      }
    });
    return el("div", {}, [
      el("div", { class: "muted", text: label }),
      el("div", { class: "cmd-box" }, [el("code", { text: cmd }), btn])
    ]);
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
      const chevron = isOpen ? "▾" : "▸";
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
          el("span", { class: "folder-chevron", text: chevron }),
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
      frag.appendChild(el("button", {
        type: "button",
        class: "file-item" + (state.selectedFile === f.path ? " active" : ""),
        title: f.path,
        onClick: () => { state.selectedFile = f.path; render(); }
      }, [
        el("span", { text: entry.basename }),
        entry.riskCount
          ? el("span", { class: "badge badge-medium", text: String(entry.riskCount) })
          : el("span", { class: "muted", text: f.lines + "L" })
      ]));
    });

    return frag;
  }

  function renderOverview() {
    const u = UI[state.lang];
    const sum = DATA.scan.summary || {};
    const risks = DATA.risks || [];
    const highCount = risks.filter((r) => r.severity === "High").length;
    const secChecks = DATA.devDocs.securityAudit || [];
    const secPass = secChecks.filter((c) => String(c.status).toUpperCase() === "PASS").length;

    const root = el("div", { class: "stack-gap" });

    root.appendChild(el("div", { class: "stats-grid" }, [
      el("div", { class: "stat-card" }, [el("div", { class: "stat-label", text: u.stats.files }), el("div", { class: "stat-val", text: String(sum.totalFiles || 0) })]),
      el("div", { class: "stat-card" }, [el("div", { class: "stat-label", text: u.stats.lines }), el("div", { class: "stat-val", text: String(sum.totalLines || 0) })]),
      el("div", { class: "stat-card" }, [el("div", { class: "stat-label", text: u.stats.risks }), el("div", { class: "stat-val", text: String(risks.length) })]),
      el("div", { class: "stat-card" }, [el("div", { class: "stat-label", text: u.stats.high }), el("div", { class: "stat-val", text: String(highCount) })]),
      el("div", { class: "stat-card" }, [el("div", { class: "stat-label", text: u.stats.sec }), el("div", { class: "stat-val", text: secPass + "/" + secChecks.length })])
    ]));

    const stack = (DATA.project && DATA.project.stack) || {};
    root.appendChild(el("div", { class: "card" }, [
      el("div", { class: "pill-row" }, [
        stack.tier ? el("span", { class: "badge badge-accent", text: stack.tier }) : null,
        stack.frontend ? el("span", { class: "badge badge-neutral", text: "FE: " + stack.frontend }) : null,
        stack.backend ? el("span", { class: "badge badge-neutral", text: "BE: " + stack.backend }) : null,
        stack.database ? el("span", { class: "badge badge-neutral", text: "DB: " + stack.database }) : null
      ]),
      el("p", { text: t(DATA.devDocs.summary || (DATA.project && DATA.project.tagline) || "") })
    ]));

    const layers = DATA.devDocs.architectureLayers || [];
    if (layers.length) {
      const lGrid = el("div", { class: "grid-2" }, layers.map((ly) =>
        el("div", { class: "card" }, [
          el("div", { style: "display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px;" }, [
            el("strong", { text: ly.layer }),
            el("span", { class: "badge badge-accent", text: ly.tech || "" })
          ]),
          el("p", { class: "muted", text: t(ly.responsibility) }),
          ly.entryPath ? fileLinePill(ly.entryPath, "") : null
        ])
      ));
      root.appendChild(el("div", {}, [el("h2", { class: "section-title", text: u.archLayers }), lGrid]));
    }

    const qs = DATA.devDocs.quickStart || {};
    const cmds = qs.commands || [];
    const envs = qs.envVars || [];
    const twoCol = el("div", { class: "grid-2" });

    const qsCard = el("div", { class: "card stack-gap" }, [el("strong", { text: u.quickStart })]);
    if (cmds.length) cmds.forEach((c) => qsCard.appendChild(copyCmdBlock(t(c.label), c.cmd || "")));
    else qsCard.appendChild(el("p", { class: "muted", text: u.noData }));
    twoCol.appendChild(qsCard);

    const envCard = el("div", { class: "card" }, [el("strong", { text: u.envVars })]);
    if (envs.length) {
      const tbl = el("table", {}, [
        el("thead", {}, el("tr", {}, [el("th", { text: "Key" }), el("th", { text: "Purpose" })])),
        el("tbody", {}, envs.map((ev) =>
          el("tr", {}, [
            el("td", { class: "mono", text: ev.name + (ev.required ? " *" : "") }),
            el("td", { class: "muted", text: t(ev.purpose) })
          ])
        ))
      ]);
      envCard.appendChild(el("div", { class: "table-wrap", style: "margin-top:10px;" }, tbl));
    } else {
      envCard.appendChild(el("p", { class: "muted", text: u.noData }));
    }
    twoCol.appendChild(envCard);
    root.appendChild(twoCol);

    return root;
  }

  function renderJourneys() {
    const journeys = DATA.devDocs.requestJourneys || [];
    if (!journeys.length) return el("div", { class: "card muted", text: UI[state.lang].noData });

    const root = el("div", { class: "stack-gap" });
    const tabs = el("div", { class: "pill-row" }, journeys.map((j) =>
      el("button", {
        type: "button",
        class: "filter-chip" + (state.selectedJourney === j.id ? " active" : ""),
        text: t(j.title),
        onClick: () => { state.selectedJourney = j.id; render(); }
      })
    ));
    root.appendChild(tabs);

    const active = journeys.find((j) => j.id === state.selectedJourney) || journeys[0];
    root.appendChild(el("div", { class: "card" }, [
      el("h2", { class: "section-title", text: t(active.title) }),
      el("p", { class: "muted", text: t(active.description) })
    ]));

    const stepsWrap = el("div", { class: "journey-steps" });
    (active.steps || []).forEach((st, idx) => {
      stepsWrap.appendChild(el("div", { class: "step-card" }, [
        el("div", { style: "display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:6px;" }, [
          el("div", { style: "display:flex;align-items:center;gap:8px;" }, [
            el("span", { class: "badge badge-accent", text: (idx + 1) + ". " + (st.stage || "STEP") }),
            el("strong", { text: t(st.title) })
          ]),
          st.file ? fileLinePill(st.file, st.lines || "") : null
        ]),
        el("p", { class: "muted", style: "margin:4px 0 0;", text: t(st.detail) })
      ]));
    });
    root.appendChild(stepsWrap);
    return root;
  }

  function renderExplorer() {
    const u = UI[state.lang];
    const files = DATA.scan.files || [];
    const layers = ["ALL"].concat(Array.from(new Set(files.map((f) => f.layer))));
    const q = state.search.trim().toLowerCase();

    const filtered = files.filter((f) => {
      if (state.layerFilter !== "ALL" && f.layer !== state.layerFilter) return false;
      if (q && !f.path.toLowerCase().includes(q)) return false;
      return true;
    });

    const riskMap = new Map();
    (DATA.risks || []).forEach((r) => {
      if (r.file) riskMap.set(r.file, (riskMap.get(r.file) || 0) + 1);
    });

    const treeRoot = buildFolderTree(filtered, riskMap);

    const root = el("div", { class: "stack-gap" });
    root.appendChild(el("div", { class: "pill-row" }, layers.map((ly) =>
      el("button", {
        type: "button",
        class: "filter-chip" + (state.layerFilter === ly ? " active" : ""),
        text: ly === "ALL" ? u.layerAll : ly,
        onClick: () => { state.layerFilter = ly; render(); }
      })
    )));

    const grid = el("div", { class: "explorer-grid" });
    const treeCard = el("div", { class: "card tree-card" });

    treeCard.appendChild(el("div", { class: "tree-toolbar" }, [
      el("strong", { style: "font-size:13px;", text: u.treeTitle + " (" + filtered.length + ")" }),
      el("div", { class: "tree-actions" }, [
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
      treeBody.appendChild(el("div", { class: "muted", text: u.noData }));
    } else {
      treeBody.appendChild(renderTreeNode(treeRoot, Boolean(q)));
    }
    treeCard.appendChild(treeBody);
    grid.appendChild(treeCard);

    const current = files.find((f) => f.path === state.selectedFile) || filtered[0];
    const detailCard = el("div", { class: "card stack-gap" });
    if (!current) {
      detailCard.appendChild(el("div", { class: "muted", text: u.noData }));
    } else {
      const note = (DATA.devDocs.fileNotes && DATA.devDocs.fileNotes[current.path]) || null;
      detailCard.appendChild(el("div", {}, [
        el("div", { class: "pill-row", style: "margin-bottom:8px;" }, [
          el("span", { class: "badge badge-accent", text: current.layer }),
          el("span", { class: "badge badge-neutral", text: current.language }),
          el("span", { class: "badge badge-neutral", text: current.lines + " lines" })
        ]),
        el("h2", { class: "section-title mono", text: current.path }),
        note && note.role ? el("p", { class: "muted", text: t(note.role) }) : null
      ]));

      if (note && note.keyHighlights && note.keyHighlights.length) {
        const hlWrap = el("div", { class: "stack-gap" });
        note.keyHighlights.forEach((h) => {
          hlWrap.appendChild(el("div", { class: "step-card" }, [
            el("div", { style: "display:flex;justify-content:space-between;gap:8px;align-items:center;" }, [
              el("strong", { class: "mono", text: h.symbol || "" }),
              el("span", { class: "badge badge-neutral mono", text: "L" + (h.lines || "?") })
            ]),
            el("p", { class: "muted", style: "margin:4px 0 0;", text: t(h.note) })
          ]));
        });
        detailCard.appendChild(hlWrap);
      }

      const syms = current.symbols || [];
      detailCard.appendChild(el("strong", { text: u.symbols }));
      if (syms.length) {
        const tbl = el("table", {}, [
          el("thead", {}, el("tr", {}, [el("th", { text: "Kind" }), el("th", { text: "Symbol" }), el("th", { text: "Lines" })])),
          el("tbody", {}, syms.map((s) =>
            el("tr", {}, [
              el("td", {}, el("span", { class: "badge badge-neutral", text: s.kind })),
              el("td", { class: "mono", text: s.name }),
              el("td", { class: "mono", text: "L" + s.line + (s.endLine && s.endLine > s.line ? "-L" + s.endLine : "") })
            ])
          ))
        ]);
        detailCard.appendChild(el("div", { class: "table-wrap" }, tbl));
      } else {
        detailCard.appendChild(el("div", { class: "muted", text: u.noData }));
      }

      const fRisks = (DATA.risks || []).filter((r) => r.file === current.path);
      if (fRisks.length) {
        detailCard.appendChild(el("strong", { text: u.attachedRisks }));
        fRisks.forEach((r) => {
          detailCard.appendChild(el("div", { class: "risk-card" }, [
            el("div", { class: "pill-row", style: "margin-bottom:6px;" }, [
              sevBadge(r.severity),
              el("span", { class: "badge badge-neutral", text: r.category || "Risk" }),
              el("span", { class: "badge badge-neutral mono", text: "L" + (r.lines || "?") })
            ]),
            el("strong", { text: t(r.title) }),
            el("p", { class: "muted", text: t(r.why) }),
            el("p", { text: u.fix + " " + t(r.mitigation) })
          ]));
        });
      }
    }

    grid.appendChild(detailCard);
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

    const root = el("div", { class: "stack-gap" });
    root.appendChild(el("div", { class: "pill-row" }, ["ALL", "High", "Medium", "Low"].map((sv) =>
      el("button", {
        type: "button",
        class: "filter-chip" + (state.sevFilter === sv ? " active" : ""),
        text: sv === "ALL" ? u.sevAll : sv,
        onClick: () => { state.sevFilter = sv; render(); }
      })
    )));

    if (!risks.length) {
      root.appendChild(el("div", { class: "card muted", text: u.noData }));
      return root;
    }

    risks.forEach((r) => {
      root.appendChild(el("div", { class: "risk-card" }, [
        el("div", { style: "display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:8px;" }, [
          el("div", { style: "display:flex;gap:8px;align-items:center;" }, [
            sevBadge(r.severity),
            el("span", { class: "badge badge-neutral", text: r.category || "Bug" }),
            r.source ? el("span", { class: "badge badge-neutral", text: r.source }) : null
          ]),
          r.file ? fileLinePill(r.file, r.lines || "") : null
        ]),
        el("div", { style: "font-weight:700;font-size:15px;margin-bottom:6px;", text: t(r.title) }),
        r.excerpt ? el("div", { class: "cmd-box", style: "margin-bottom:8px;" }, el("code", { text: r.excerpt })) : null,
        el("p", { class: "muted", style: "margin:4px 0;", text: u.why + " " + t(r.why) }),
        el("p", { style: "margin:4px 0 0;", text: u.fix + " " + t(r.mitigation) })
      ]));
    });
    return root;
  }

  function renderAudits() {
    const u = UI[state.lang];
    const root = el("div", { class: "stack-gap" });

    function auditCard(titleText, items) {
      const card = el("div", { class: "card" }, [el("h2", { class: "section-title", text: titleText })]);
      if (!items || !items.length) {
        card.appendChild(el("p", { class: "muted", text: u.noData }));
        return card;
      }
      const tbl = el("table", {}, [
        el("thead", {}, el("tr", {}, [el("th", { text: "Check" }), el("th", { text: "Status" }), el("th", { text: "Evidence" })])),
        el("tbody", {}, items.map((it) =>
          el("tr", {}, [
            el("td", { text: t(it.check) }),
            el("td", {}, statusBadge(it.status)),
            el("td", { class: "mono muted", text: it.evidence || "-" })
          ])
        ))
      ]);
      card.appendChild(el("div", { class: "table-wrap" }, tbl));
      return card;
    }

    root.appendChild(el("div", { class: "grid-2" }, [
      auditCard(u.secAudit, DATA.devDocs.securityAudit),
      auditCard(u.perfAudit, DATA.devDocs.performanceAudit)
    ]));

    const apis = DATA.devDocs.apiEndpoints || [];
    const apiCard = el("div", { class: "card" }, [el("h2", { class: "section-title", text: u.apis })]);
    if (apis.length) {
      const tbl = el("table", {}, [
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
      apiCard.appendChild(el("div", { class: "table-wrap" }, tbl));
    } else {
      apiCard.appendChild(el("p", { class: "muted", text: u.noData }));
    }
    root.appendChild(apiCard);
    return root;
  }

  function renderOps() {
    const u = UI[state.lang];
    const root = el("div", { class: "stack-gap" });
    const logSpec = DATA.devDocs.loggingAndErrors || {};

    const logCard = el("div", { class: "card" }, [
      el("h2", { class: "section-title", text: u.logging }),
      el("div", { class: "pill-row", style: "margin-top:10px;" }, [
        el("span", { class: "badge badge-accent", text: "Format: " + (logSpec.format || "Structured JSON") }),
        el("span", { class: "badge badge-neutral", text: "Correlation Header: " + (logSpec.correlationHeader || "X-Request-Id") })
      ]),
      el("div", { class: "muted", style: "margin-bottom:8px;", text: "Redacted Fields ([REDACTED]):" }),
      el("div", { class: "pill-row" }, (logSpec.redactedFields || []).map((f) => el("span", { class: "badge badge-high mono", text: f })))
    ]);
    root.appendChild(logCard);

    const errCodes = logSpec.errorCodes || [];
    const errCard = el("div", { class: "card" }, [el("h2", { class: "section-title", text: u.errMatrix })]);
    if (errCodes.length) {
      const tbl = el("table", {}, [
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
      errCard.appendChild(el("div", { class: "table-wrap" }, tbl));
    } else {
      errCard.appendChild(el("p", { class: "muted", text: u.noData }));
    }
    root.appendChild(errCard);

    const decs = DATA.devDocs.businessDecisions || [];
    const decCard = el("div", { class: "card" }, [el("h2", { class: "section-title", text: u.decisions })]);
    if (decs.length) {
      const tbl = el("table", {}, [
        el("thead", {}, el("tr", {}, [el("th", { text: "Topic" }), el("th", { text: "Approved Decision" }), el("th", { text: "Source" })])),
        el("tbody", {}, decs.map((d) =>
          el("tr", {}, [
            el("td", { style: "font-weight:600;", text: t(d.topic) }),
            el("td", { text: t(d.decision) }),
            el("td", { class: "mono muted", text: d.source || "docs/brd-clarified.md" })
          ])
        ))
      ]);
      decCard.appendChild(el("div", { class: "table-wrap" }, tbl));
    } else {
      decCard.appendChild(el("p", { class: "muted", text: u.noData }));
    }
    root.appendChild(decCard);

    return root;
  }

  function render() {
    document.documentElement.setAttribute("data-theme", state.theme);
    document.documentElement.setAttribute("lang", state.lang);
    localStorage.setItem("devdocs_lang", state.lang);
    localStorage.setItem("devdocs_theme", state.theme);

    const u = UI[state.lang];
    document.getElementById("kickerText").textContent = u.kicker;
    document.getElementById("brandName").textContent = (DATA.project && DATA.project.name) || "Project";
    document.getElementById("brandMeta").textContent = "v" + ((DATA.project && DATA.project.version) || "1.0.0") + " • " + ((DATA.project && DATA.project.generatedAt) || "");
    document.getElementById("langBtn").textContent = state.lang === "id" ? "Bahasa: ID" : "Lang: EN";
    document.getElementById("themeBtn").textContent = state.theme === "dark" ? "Theme: Dark" : "Theme: Light";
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
      }, [el("span", { text: u.nav[tb] }), countBadge]));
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


def build_html(manifest: dict[str, Any], scan_report: dict[str, Any], out_path: Path) -> None:
    project = manifest.get("project", {})
    dev_docs = manifest.get("devDocs", {})
    merged_risks = merge_risks(dev_docs.get("bugRiskRadar", []), scan_report.get("staticRisks", []))

    payload = {
        "project": project,
        "devDocs": dev_docs,
        "scan": {
            "scannedAt": scan_report.get("scannedAt", ""),
            "summary": scan_report.get("summary", {}),
            "files": scan_report.get("files", []),
        },
        "risks": merged_risks,
    }

    safe_title = html.escape(f"{project.get('name', 'Project')} — Developer Documentation", quote=True)
    html_out = HTML_TEMPLATE.replace("__PAGE_TITLE__", safe_title).replace("__PAYLOAD_JSON__", safe_json_for_script(payload))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_out, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate interactive bilingual XSS-safe Developer Documentation (.html).")
    parser.add_argument("--manifest", required=True, help="Path to .docs-manifest.json")
    parser.add_argument("--scan", required=True, help="Path to .scan-report.json from scan_codebase.py")
    parser.add_argument("--out", required=True, help="Output .html file path")
    args = parser.parse_args()

    manifest = json.loads(Path(args.manifest).resolve().read_text(encoding="utf-8"))
    scan_report = json.loads(Path(args.scan).resolve().read_text(encoding="utf-8"))
    out_path = Path(args.out).resolve()
    build_html(manifest, scan_report, out_path)
    print(f"Generated Interactive Dev Docs -> {out_path} ({out_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
