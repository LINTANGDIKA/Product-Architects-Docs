#!/usr/bin/env python3
"""
100% READ-ONLY Codebase Scanner for product-architect-docs (v1.2).

Security guarantees:
- Uses Python standard library only (zero third-party dependencies).
- Strictly read-only: NEVER executes, imports, evaluates, or modifies target code.
- Skips secret files (.env, *.pem, *.key) and framework/runtime directories
  (node_modules, vendor, storage, bootstrap/cache, .git, etc.).
- Extracts exact 1-based line numbers for symbols/routes/tables (including full
  PHP class/interface/trait/enum/method support and Laravel routes) and detects
  static security, performance, and maintainability/bug risks.
"""

from __future__ import annotations

import argparse
import bisect
import datetime
import json
import os
import re
from pathlib import Path
from typing import Any

SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    "dist",
    "build",
    ".next",
    ".nuxt",
    ".svelte-kit",
    ".turbo",
    ".cache",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".venv",
    "venv",
    "env",
    "bin",
    "obj",
    "target",
    "vendor",
    "storage",
    "coverage",
    ".idea",
    ".vscode",
    "docs",
}

SKIP_REL_DIR_PREFIXES = (
    "bootstrap/cache",
    "backend/bootstrap/cache",
    "public/build",
    "backend/public/build",
)

SKIP_FILE_NAMES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "uv.lock",
    "Cargo.lock",
    "composer.lock",
}

SENSITIVE_FILE_PATTERNS = (
    re.compile(r"^\.env(\..+)?$", re.IGNORECASE),
    re.compile(r"\.(pem|key|pfx|p12|crt|jks|keystore)$", re.IGNORECASE),
)

ALLOWED_ENV_TEMPLATES = {".env.example", ".env.sample", ".env.template"}

SOURCE_EXT_LANG = {
    ".ts": "TypeScript",
    ".tsx": "TypeScript (React)",
    ".js": "JavaScript",
    ".jsx": "JavaScript (React)",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".vue": "Vue",
    ".svelte": "Svelte",
    ".py": "Python",
    ".cs": "C#",
    ".java": "Java",
    ".kt": "Kotlin",
    ".go": "Go",
    ".rs": "Rust",
    ".php": "PHP",
    ".rb": "Ruby",
    ".sql": "SQL",
    ".prisma": "Prisma",
    ".graphql": "GraphQL",
    ".gql": "GraphQL",
    ".html": "HTML",
    ".css": "CSS",
    ".scss": "SCSS",
    ".json": "JSON",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".toml": "TOML",
    ".xml": "XML",
    ".md": "Markdown",
    ".sh": "Shell",
    ".ps1": "PowerShell",
    ".dockerfile": "Docker",
}

MAX_FILE_BYTES = 1_000_000  # 1 MB safety ceiling

# Symbol extraction patterns (regex-based, purely textual, never executes code)
SYMBOL_PATTERNS = [
    ("class", re.compile(r"^\s*(?:export\s+)?(?:default\s+)?(?:abstract\s+|public\s+|private\s+|internal\s+|sealed\s+|final\s+)?class\s+([A-Za-z_][A-Za-z0-9_]*)")),
    ("interface", re.compile(r"^\s*(?:export\s+)?(?:public\s+|internal\s+)?interface\s+([A-Za-z_][A-Za-z0-9_]*)")),
    ("function", re.compile(r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(")),
    ("function", re.compile(r"^\s*(?:export\s+)?(?:const|let)\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?:async\s*)?\([^)]*\)\s*(?::[^=]+)?=>")),
    ("function", re.compile(r"^\s*(?:async\s+)?def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(")),
    ("function", re.compile(r"^\s*func\s+(?:\([^)]*\)\s*)?([A-Za-z_][A-Za-z0-9_]*)\s*\(")),
    ("route", re.compile(r"(?:app|router|fastify)\.(get|post|put|patch|delete)\s*\(\s*['\"`]([^'\"`]+)['\"`]", re.IGNORECASE)),
    ("route", re.compile(r"Route::(get|post|put|patch|delete|apiResource|resource)\s*\(\s*['\"]([^'\"]+)['\"]", re.IGNORECASE)),
    ("route", re.compile(r"@(?:Get|Post|Put|Patch|Delete|RequestMapping|app\.(?:get|post|put|patch|delete)|router\.(?:get|post|put|patch|delete))\s*\(\s*['\"]([^'\"]*)['\"]", re.IGNORECASE)),
    ("table", re.compile(r"^\s*(?:CREATE\s+TABLE(?:\s+IF\s+NOT\s+EXISTS)?|model)\s+[`\"']?([A-Za-z_][A-Za-z0-9_.]*)[`\"']?", re.IGNORECASE)),
    ("table", re.compile(r"Schema::create\s*\(\s*['\"]([A-Za-z_][A-Za-z0-9_]*)['\"]")),
]

# PHP declarations are matched on masked text (see mask_php), so strings and comments never count.
PHP_TYPE_RE = re.compile(
    r"(?<![\w$>:\\])(class|interface|trait|enum)\s+(?!(?:extends|implements)\b)([^\W\d]\w*)(?=\s*(?:\{|:|extends\b|implements\b))",
    re.IGNORECASE,
)
PHP_FUNCTION_RE = re.compile(r"(?<![\w$>:\\])function\s+(?:&\s*)?([^\W\d]\w*)\s*\(", re.IGNORECASE)
PHP_SKIP_RE = re.compile(
    r"""(?P<close>\?>)"""
    r"""|(?P<comment>/\*.*?(?:\*/|\Z)|(?://|\#(?!\[))[^\n]*?(?=\?>|\n|\Z))"""
    r"""|(?P<heredoc><<<[ \t]*(?P<q>["']?)(?P<tag>[^\W\d]\w*)(?P=q)\r?\n(?:.*?\n)??[ \t]*(?P=tag)\b)"""
    r"""|(?P<string>'(?:[^'\\]|\\.)*(?:'|\Z)|"(?:[^"\\]|\\.)*(?:"|\Z)|`(?:[^`\\]|\\.)*(?:`|\Z))""",
    re.DOTALL,
)
PHP_SIGNATURE_RE = re.compile(r"[()\[\]{;]")
PHP_OPEN_RE = re.compile(r"<\?(?:php\b|=)", re.IGNORECASE)

# Static Risk Rules (Security, Performance, Potential Bugs)
RISK_RULES: list[dict[str, Any]] = [
    {
        "id": "SEC-HARDCODED-SECRET",
        "severity": "High",
        "category": "Security",
        "regex": re.compile(
            r"""(?i)\b(password|passwd|secret|api_?key|jwt_?secret|private_?key|access_?token)\b\s*[:=]\s*['"](?!<|\$\{|process\.env|os\.env|REDACTED|your[-_]|changeme|example)([A-Za-z0-9_\-\/+=\.]{8,})['"]"""
        ),
        "skip_paths": (".env.example", "test", "spec", "mock", "fixture", "seeder", "factory"),
        "title": {
            "id": "Indikasi secret / kredensial hardcoded di source code",
            "en": "Potential hardcoded secret or credential in source code",
        },
        "why": {
            "id": "Kredensial di kode mudah bocor lewat repository atau reverse engineering dan cepat ditemukan bot penyerang.",
            "en": "Hardcoded secrets leak easily through repositories and are rapidly harvested by automated scanners.",
        },
        "mitigation": {
            "id": "Pindahkan ke environment variable (.env) dan dokumentasikan placeholder-nya di .env.example.",
            "en": "Move secrets into environment variables (.env) and document placeholders in .env.example.",
        },
    },
    {
        "id": "SEC-RAW-SQL-INTERPOLATION",
        "severity": "High",
        "category": "Security",
        "regex": re.compile(
            r"""(?i)(?:f["']|`)\s*(?:SELECT|INSERT|UPDATE|DELETE)\b[^"'`]*(\$\{|\{)[A-Za-z0-9_.\[\]]+"""
        ),
        "skip_paths": ("test", "spec"),
        "title": {
            "id": "Potensi SQL Injection dari interpolasi string query",
            "en": "Potential SQL Injection via string-interpolated query",
        },
        "why": {
            "id": "Menyisipkan variabel langsung ke string SQL memungkinkan penyerang mengubah struktur query dan mencuri/menghapus data.",
            "en": "Interpolating variables directly into SQL strings allows attackers to manipulate queries and exfiltrate or corrupt data.",
        },
        "mitigation": {
            "id": "Gunakan parameterized query (? / $1 / :param) atau ORM query builder yang aman.",
            "en": "Use parameterized queries (? / $1 / :param) or a typed ORM query builder.",
        },
    },
    {
        "id": "SEC-UNSAFE-HTML",
        "severity": "High",
        "category": "Security",
        "regex": re.compile(r"""(?:dangerouslySetInnerHTML|\.innerHTML\s*=|v-html\s*=|document\.write\s*\()"""),
        "skip_paths": ("test", "spec"),
        "title": {
            "id": "Render HTML mentah berpotensi Cross-Site Scripting (XSS)",
            "en": "Raw HTML injection risk (Cross-Site Scripting / XSS)",
        },
        "why": {
            "id": "Jika input user masuk tanpa sanitasi ketat, penyerang bisa menjalankan JavaScript berbahaya di browser korban.",
            "en": "Unescaped user input rendered as HTML lets attackers execute arbitrary JavaScript in victim browsers.",
        },
        "mitigation": {
            "id": "Gunakan textContent / auto-escaping framework, atau sanitasi ketat dengan DOMPurify bila HTML wajib dirender.",
            "en": "Prefer textContent/framework auto-escaping, or sanitize strictly with DOMPurify if rich HTML is unavoidable.",
        },
    },
    {
        "id": "SEC-DYNAMIC-EVAL",
        "severity": "High",
        "category": "Security",
        "regex": re.compile(r"""\b(?:eval|exec)\s*\(|new\s+Function\s*\("""),
        "skip_paths": ("test", "spec"),
        "title": {
            "id": "Penggunaan eval/exec/new Function berisiko eksekusi kode liar",
            "en": "Dynamic code execution (eval/exec/new Function) detected",
        },
        "why": {
            "id": "Eksekusi kode dinamis membuka celah Remote Code Execution (RCE) atau injeksi script.",
            "en": "Dynamic code execution creates severe Remote Code Execution (RCE) and injection vectors.",
        },
        "mitigation": {
            "id": "Ganti dengan parser data aman (misal JSON.parse) atau mapping fungsi eksplisit.",
            "en": "Replace with safe data parsing (e.g., JSON.parse) or explicit function dispatch tables.",
        },
    },
    {
        "id": "SEC-WILDCARD-CORS",
        "severity": "Medium",
        "category": "Security",
        "regex": re.compile(r"""(?i)(?:Access-Control-Allow-Origin['"]?\s*[:=,]\s*['"]\*['"]|origin\s*:\s*(?:true|['"]\*['"]))"""),
        "skip_paths": ("test", "spec"),
        "title": {
            "id": "Konfigurasi CORS terlalu longgar (wildcard * / origin: true)",
            "en": "Overly permissive CORS configuration (* or origin: true)",
        },
        "why": {
            "id": "Origin terbuka lebar memudahkan domain asing mengakses API jika dipadukan dengan kredensial atau token.",
            "en": "Unrestricted origins can expose authenticated endpoints to unauthorized third-party websites.",
        },
        "mitigation": {
            "id": "Batasi CORS hanya ke daftar origin frontend resmi dari environment variable.",
            "en": "Restrict CORS to an explicit allow-list of trusted frontend origins via environment config.",
        },
    },
    {
        "id": "SEC-TLS-DISABLED",
        "severity": "High",
        "category": "Security",
        "regex": re.compile(r"""(?:rejectUnauthorized\s*:\s*false|verify\s*=\s*False|NODE_TLS_REJECT_UNAUTHORIZED\s*=\s*['"]?0)"""),
        "skip_paths": ("test", "spec"),
        "title": {
            "id": "Verifikasi sertifikat TLS/SSL dinonaktifkan",
            "en": "TLS/SSL certificate verification disabled",
        },
        "why": {
            "id": "Menonaktifkan validasi TLS membuka celah serangan Man-in-the-Middle (MitM).",
            "en": "Disabling TLS verification exposes network traffic to Man-in-the-Middle (MitM) attacks.",
        },
        "mitigation": {
            "id": "Aktifkan verifikasi sertifikat TLS di semua environment staging/production.",
            "en": "Keep TLS certificate verification enabled in staging and production environments.",
        },
    },
    {
        "id": "SEC-SENSITIVE-LOG",
        "severity": "Medium",
        "category": "Security",
        "regex": re.compile(r"""(?i)(?:console\.log|logger\.(?:info|debug|warn|error)|logging\.(?:info|debug|warning|error)|print)\s*\([^)]*\b(password|token|secret|authorization|otp|cvv)\b"""),
        "skip_paths": ("test", "spec"),
        "title": {
            "id": "Potensi kebocoran data sensitif ke dalam log",
            "en": "Potential sensitive data leakage into application logs",
        },
        "why": {
            "id": "Log yang mencatat password, token, atau OTP menjadi target empuk jika sistem log/monitoring diakses pihak tidak berwenang.",
            "en": "Logging passwords, tokens, or OTPs creates credential exposure if log storage is compromised.",
        },
        "mitigation": {
            "id": "Pastikan nilai sensitif selalu melewati fungsi redaction ([REDACTED]) sebelum dicatat ke log.",
            "en": "Always redact sensitive keys to [REDACTED] via a centralized logger sanitizer.",
        },
    },
    {
        "id": "PERF-SELECT-STAR-UNBOUNDED",
        "severity": "Medium",
        "category": "Performance",
        "regex": re.compile(r"""(?i)\bSELECT\s+\*\s+FROM\b(?![\s\S]{0,120}\bLIMIT\b)"""),
        "skip_paths": ("test", "spec", "migration"),
        "title": {
            "id": "Query SELECT * tanpa batas LIMIT terdeteksi",
            "en": "Unbounded SELECT * query without LIMIT detected",
        },
        "why": {
            "id": "Saat tabel tumbuh puluhan ribu baris, mengambil semua kolom & baris sekaligus memicu lonjakan RAM, latency tinggi, dan timeout.",
            "en": "As tables grow, fetching all columns and rows without pagination causes memory spikes and timeouts.",
        },
        "mitigation": {
            "id": "Pilih hanya kolom yang diperlukan (projection) dan wajib tambahkan pagination (LIMIT/OFFSET atau cursor).",
            "en": "Project only required columns and enforce cursor or bounded offset pagination.",
        },
    },
    {
        "id": "BUG-EMPTY-CATCH",
        "severity": "Medium",
        "category": "Bug",
        "regex": re.compile(r"""(?:catch\s*(?:\([^)]*\))?\s*\{\s*\}|except(?:\s+[A-Za-z0-9_.,\s()]+)?:\s*pass\b)"""),
        "skip_paths": ("test", "spec"),
        "title": {
            "id": "Blok error handling kosong (silent failure)",
            "en": "Empty catch/except block swallows errors silently",
        },
        "why": {
            "id": "Error yang ditelan diam-diam membuat bug produksi sangat sulit dilacak dan bisa menyebabkan state data korup.",
            "en": "Swallowing exceptions hides production failures and can leave application data in an inconsistent state.",
        },
        "mitigation": {
            "id": "Catat error detail dengan Correlation ID ke structured logger dan tangani fallback atau tampilkan notifikasi aman.",
            "en": "Log structured diagnostics with a Correlation ID and handle fallback or return a safe user error.",
        },
    },
    {
        "id": "BUG-TODO-FIXME",
        "severity": "Low",
        "category": "Bug",
        "regex": re.compile(r"""(?://|#|\*)\s*(?:TODO|FIXME|HACK|XXX)\b[:\s]*(.*)""", re.IGNORECASE),
        "skip_paths": (),
        "title": {
            "id": "Catatan TODO / FIXME / HACK masih tertinggal di kode",
            "en": "Unresolved TODO / FIXME / HACK marker left in code",
        },
        "why": {
            "id": "Penanda kerjaan tertunda sering kali menyimpan edge case atau shortcut sementara yang rawan jadi bug di kemudian hari.",
            "en": "Deferred work markers often hide unhandled edge cases or temporary shortcuts that fail later.",
        },
        "mitigation": {
            "id": "Selesaikan sebelum rilis produksi atau pindahkan ke issue tracker dengan prioritas jelas.",
            "en": "Resolve before production release or track explicitly in the issue backlog.",
        },
    },
    {
        "id": "BUG-HARDCODED-LOCALHOST",
        "severity": "Low",
        "category": "Bug",
        "regex": re.compile(r"""https?://(?:localhost|127\.0\.0\.1)(?::\d+)?"""),
        "skip_paths": (".env.example", "test", "spec", "config", "vite.config", "next.config", "README"),
        "title": {
            "id": "URL localhost hardcoded di kode aplikasi",
            "en": "Hardcoded localhost URL found in application source",
        },
        "why": {
            "id": "Aplikasi akan gagal terhubung ke API saat dideploy ke server staging atau production.",
            "en": "Requests will fail once deployed outside local development environments.",
        },
        "mitigation": {
            "id": "Ambil base URL dari environment variable (mis. VITE_API_URL / NEXT_PUBLIC_API_URL / API_BASE_URL).",
            "en": "Read base URLs from environment variables instead of hardcoding localhost.",
        },
    },
]

LOOP_RE = re.compile(r"""^\s*(?:for\s*\(|for\s+.+\s+in\s+|while\s*\(|\.forEach\s*\(|\.map\s*\()""")
AWAIT_IO_RE = re.compile(r"""\b(?:await\s+(?:fetch|axios|db|prisma|knex|sequelize|pool|client|session|repo|repository)|\.query\s*\(|\.execute\s*\(|\.findOne\s*\(|\.findUnique\s*\()""")


def guess_layer(rel_posix: str, ext: str) -> str:
    low = rel_posix.lower()
    parts = low.split("/")
    if any(p in ("test", "tests", "__tests__", "spec", "e2e") for p in parts) or ".test." in low or ".spec." in low:
        return "Tests"
    if ext in (".sql", ".prisma") or any(p in ("migrations", "migration", "prisma", "db", "database", "schema") for p in parts):
        return "Database"
    if any(p in ("frontend", "client", "web", "ui", "components", "pages", "views") for p in parts) or ext in (".tsx", ".jsx", ".vue", ".svelte", ".css", ".scss", ".html"):
        return "Frontend"
    if any(p in ("backend", "server", "api", "controllers", "services", "routes", "middleware", "repositories", "models") for p in parts):
        return "Backend"
    if ext in (".json", ".yaml", ".yml", ".toml", ".xml", ".sh", ".ps1") or "config" in low or low.startswith("."):
        return "Config"
    if ext == ".md":
        return "Docs"
    return "Backend" if ext in (".py", ".go", ".cs", ".java", ".kt", ".rs", ".php", ".rb") else "Other"


def is_sensitive_file(name: str) -> bool:
    if name.lower() in ALLOWED_ENV_TEMPLATES:
        return False
    return any(p.search(name) for p in SENSITIVE_FILE_PATTERNS)


def mask_php(text: str) -> str:
    """Blank out inline HTML, comments, and strings. Offsets and line breaks stay the same."""

    def blank(chunk: str) -> str:
        return re.sub(r"[^\n]", " ", chunk)

    out: list[str] = []
    pos = 0
    while pos < len(text):
        opening = PHP_OPEN_RE.search(text, pos)
        if opening is None:
            break
        out.append(blank(text[pos : opening.end()]))
        pos = opening.end()
        for token in PHP_SKIP_RE.finditer(text, pos):
            out.append(text[pos : token.start()])
            out.append(blank(token.group()))
            pos = token.end()
            if token.group("close"):
                break
        else:
            out.append(text[pos:])
            pos = len(text)
    out.append(blank(text[pos:]))
    return "".join(out)


def extract_php_symbols(text: str) -> list[dict[str, Any]]:
    """Find PHP types, functions, and methods with their real first and last lines."""
    code = mask_php(text)
    line_starts = [0] + [m.end() for m in re.finditer(r"\n", code)]

    def line_of(offset: int) -> int:
        return bisect.bisect_right(line_starts, offset)

    closing: dict[int, int] = {}
    opened: list[int] = []
    for m in re.finditer(r"[{}]", code):
        if m.group() == "{":
            opened.append(m.start())
        elif opened:
            closing[opened.pop()] = m.start()

    def end_of(start: int) -> tuple[int, int]:
        depth = 0
        for m in PHP_SIGNATURE_RE.finditer(code, start):
            char = m.group()
            if char in "([":
                depth += 1
            elif char in ")]":
                depth -= 1
            elif depth == 0:
                return m.start(), closing.get(m.start(), m.start())
        return start, start

    symbols: list[dict[str, Any]] = []
    for m in PHP_TYPE_RE.finditer(code):
        _, end = end_of(m.end())
        symbols.append(
            {
                "kind": m.group(1).lower(),
                "name": m.group(2),
                "line": line_of(m.start()),
                "endLine": line_of(end),
                "_at": m.start(),
            }
        )

    type_bodies = {end_of(m.end())[0] for m in PHP_TYPE_RE.finditer(code)}
    for m in re.finditer(r"\bnew\s+(?:readonly\s+)?class\b", code, re.IGNORECASE):
        type_bodies.add(end_of(m.end())[0])
    enclosing: list[int] = []
    braces = iter(re.finditer(r"[{}]", code))
    brace = next(braces, None)
    for m in PHP_FUNCTION_RE.finditer(code):
        while brace is not None and brace.start() < m.start():
            if brace.group() == "{":
                enclosing.append(brace.start())
            elif enclosing:
                enclosing.pop()
            brace = next(braces, None)
        kind = "method" if enclosing and enclosing[-1] in type_bodies else "function"
        _, end = end_of(m.end() - 1)
        symbols.append(
            {
                "kind": kind,
                "name": m.group(1),
                "line": line_of(m.start()),
                "endLine": line_of(end),
                "_at": m.start(),
            }
        )

    symbols.sort(key=lambda s: s.pop("_at"))
    return symbols


def scan_file(path: Path, rel_posix: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    ext = path.suffix.lower()
    lang = SOURCE_EXT_LANG.get(ext, "Docker" if path.name.lower() == "dockerfile" else "Text")
    layer = guess_layer(rel_posix, ext)

    try:
        raw = path.read_bytes()
    except OSError:
        return (
            {
                "path": rel_posix,
                "language": lang,
                "layer": layer,
                "lines": 0,
                "bytes": 0,
                "symbols": [],
                "skipped": "unreadable",
            },
            [],
        )

    if b"\x00" in raw[:4096]:
        return (
            {
                "path": rel_posix,
                "language": "Binary",
                "layer": layer,
                "lines": 0,
                "bytes": len(raw),
                "symbols": [],
                "skipped": "binary",
            },
            [],
        )

    text = raw.decode("utf-8", errors="replace")
    lines = text.splitlines()
    is_php = ext == ".php"
    symbols: list[dict[str, Any]] = extract_php_symbols(text) if is_php else []
    risks: list[dict[str, Any]] = []
    low_path = rel_posix.lower()

    recent_loop_line: int | None = None

    for idx, line in enumerate(lines, start=1):
        for kind, pat in SYMBOL_PATTERNS:
            if is_php and kind not in ("route", "table"):
                continue
            m = pat.search(line)
            if m:
                if kind == "route":
                    name = " ".join(g for g in m.groups() if g)
                else:
                    name = m.group(1)
                symbols.append({"kind": kind, "name": name, "line": idx})
                break

        if LOOP_RE.search(line):
            recent_loop_line = idx
        elif recent_loop_line is not None and idx - recent_loop_line <= 8:
            if AWAIT_IO_RE.search(line) and "test" not in low_path and "spec" not in low_path:
                risks.append(
                    {
                        "ruleId": "PERF-POSSIBLE-N-PLUS-1",
                        "severity": "Medium",
                        "category": "Performance",
                        "file": rel_posix,
                        "lines": f"{recent_loop_line}-{idx}",
                        "title": {
                            "id": "Indikasi N+1 query atau I/O berulang di dalam loop",
                            "en": "Potential N+1 database/network call inside a loop",
                        },
                        "why": {
                            "id": "Menjalankan query DB atau HTTP request satu per satu di dalam loop membuat latency naik drastis saat jumlah data membesar.",
                            "en": "Executing DB queries or network calls sequentially inside loops degrades response time linearly with item count.",
                        },
                        "mitigation": {
                            "id": "Gunakan JOIN, eager loading, batch query (WHERE id IN ...), atau Promise.all dengan batas konkurensi.",
                            "en": "Use SQL JOINs, ORM eager loading, batched queries, or bounded concurrency.",
                        },
                        "excerpt": line.strip()[:140],
                    }
                )
                recent_loop_line = None
        elif recent_loop_line is not None and idx - recent_loop_line > 8:
            recent_loop_line = None

        if ext in (".md", ".json", ".lock"):
            continue
        for rule in RISK_RULES:
            if any(sp in low_path for sp in rule["skip_paths"]):
                continue
            if rule["regex"].search(line):
                risks.append(
                    {
                        "ruleId": rule["id"],
                        "severity": rule["severity"],
                        "category": rule["category"],
                        "file": rel_posix,
                        "lines": str(idx),
                        "title": rule["title"],
                        "why": rule["why"],
                        "mitigation": rule["mitigation"],
                        "excerpt": line.strip()[:140],
                    }
                )

    symbols.sort(key=lambda s: s["line"])
    for i, sym in enumerate(symbols):
        if "endLine" in sym:
            continue
        next_line = symbols[i + 1]["line"] - 1 if i + 1 < len(symbols) else len(lines)
        sym["endLine"] = max(sym["line"], min(next_line, sym["line"] + 120))

    file_entry = {
        "path": rel_posix,
        "language": lang,
        "layer": layer,
        "lines": len(lines),
        "bytes": len(raw),
        "symbols": symbols if is_php else symbols[:60],
    }
    return file_entry, risks


def scan_repository(root: Path) -> dict[str, Any]:
    files_out: list[dict[str, Any]] = []
    risks_out: list[dict[str, Any]] = []
    layer_counts: dict[str, int] = {}
    lang_lines: dict[str, int] = {}
    total_lines = 0

    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = Path(dirpath).relative_to(root).as_posix()
        kept_dirs: list[str] = []
        for d in sorted(dirnames):
            if d in SKIP_DIRS or d.startswith(".git"):
                continue
            child_rel = d if rel_dir == "." else f"{rel_dir}/{d}"
            if any(child_rel == pref or child_rel.startswith(pref + "/") for pref in SKIP_REL_DIR_PREFIXES):
                continue
            kept_dirs.append(d)
        dirnames[:] = kept_dirs

        for fname in sorted(filenames):
            if fname in SKIP_FILE_NAMES or is_sensitive_file(fname):
                continue
            fpath = Path(dirpath) / fname
            try:
                if fpath.is_symlink() or fpath.stat().st_size > MAX_FILE_BYTES:
                    continue
            except OSError:
                continue

            rel_posix = fpath.relative_to(root).as_posix()
            ext = fpath.suffix.lower()
            if ext not in SOURCE_EXT_LANG and fname.lower() not in ("dockerfile", "makefile") and fname.lower() not in ALLOWED_ENV_TEMPLATES:
                continue

            entry, file_risks = scan_file(fpath, rel_posix)
            if entry.get("skipped"):
                continue

            files_out.append(entry)
            risks_out.extend(file_risks)
            total_lines += entry["lines"]
            layer_counts[entry["layer"]] = layer_counts.get(entry["layer"], 0) + 1
            lang_lines[entry["language"]] = lang_lines.get(entry["language"], 0) + entry["lines"]

    severity_rank = {"High": 0, "Medium": 1, "Low": 2}
    risks_out.sort(key=lambda r: (severity_rank.get(r["severity"], 9), r["file"], r["lines"]))

    return {
        "scanner": "product-architect-docs/scan_codebase.py (read-only v1.2)",
        "scannedAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "rootName": root.name,
        "summary": {
            "totalFiles": len(files_out),
            "totalLines": total_lines,
            "layers": layer_counts,
            "languagesByLines": dict(sorted(lang_lines.items(), key=lambda kv: kv[1], reverse=True)),
            "riskCounts": {
                "High": sum(1 for r in risks_out if r["severity"] == "High"),
                "Medium": sum(1 for r in risks_out if r["severity"] == "Medium"),
                "Low": sum(1 for r in risks_out if r["severity"] == "Low"),
            },
        },
        "files": files_out,
        "staticRisks": risks_out,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Read-only codebase scanner with accurate line numbers and static risk radar.")
    parser.add_argument("--root", required=True, help="Root directory of the project to scan")
    parser.add_argument("--out", required=True, help="Output JSON report path")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.exists() or not root.is_dir():
        raise SystemExit(f"Error: project root does not exist or is not a directory: {root}")

    report = scan_repository(root)
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"Scan complete: {report['summary']['totalFiles']} files, "
        f"{report['summary']['totalLines']} lines, "
        f"{len(report['staticRisks'])} static risk findings -> {out_path}"
    )


if __name__ == "__main__":
    main()
