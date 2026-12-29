# Phase 7 Reference: Documentation Manifest Schema & Script Security

Before invoking `build_user_ppt.py` and `build_dev_docs.py`, generate
`<project_root>/docs/.docs-manifest.json` adhering to this schema.

## Strict Grounding Rules
1. **No Hallucinated Line Numbers:** Every `file` and `lines` entry in
   `devDocs` MUST come directly from `<project_root>/docs/.scan-report.json`
   produced by `scan_codebase.py` (or verified file reads).
2. **Explain Maps & Rationale, Not Raw Code Dumps:** Summarize each file's role,
   key symbols/endpoints, dependencies, and caveats. Include only short,
   illustrative snippets where genuinely helpful.
3. **Full Bilingual Parity:** Provide both Bahasa Indonesia (`id`) and English
   (`en`) for all narrative fields in `devDocs`.
4. **Honest Bug & Risk Radar:** Merge automated static findings from
   `.scan-report.json` with architectural/business risks you identified (e.g.,
   race conditions, scale ceilings, third-party timeouts, edge cases).

## Manifest JSON Schema

```json
{
  "project": {
    "name": "Project Name",
    "version": "1.0.0",
    "tagline": { "id": "Ringkasan 1 kalimat", "en": "One-line summary" },
    "stack": {
      "tier": "Enterprise Standard | Modern Scalable | Fast MVP",
      "frontend": "React + TypeScript",
      "backend": "NestJS (TypeScript)",
      "database": "PostgreSQL"
    },
    "generatedAt": "2026-12-28"
  },
  "userPpt": {
    "language": "id",
    "subtitle": "Panduan Pengguna & Dokumentasi Aplikasi",
    "audience": "Business Users, Operations & Stakeholders",
    "overview": [
      "Ringkasan masalah yang diselesaikan aplikasi",
      "Manfaat utama bagi pengguna",
      "Target pengguna / role yang didukung"
    ],
    "roles": [
      { "name": "Admin", "permissions": "Kelola pengguna, master data, dan laporan" },
      { "name": "Staff", "permissions": "Input dan pantau status pengajuan" }
    ],
    "features": [
      {
        "title": "Nama Fitur",
        "summary": "Penjelasan singkat manfaat fitur untuk user non-teknis",
        "steps": ["Langkah 1...", "Langkah 2...", "Langkah 3..."]
      }
    ],
    "userJourney": [
      { "step": "1. Login", "detail": "Masuk menggunakan akun terdaftar" },
      { "step": "2. Buat Pengajuan", "detail": "Isi formulir & unggah dokumen" }
    ],
    "troubleshooting": [
      {
        "symptom": "Muncul notifikasi gagal dengan Kode Referensi (ERR-XXXX)",
        "action": "Catat atau screenshot kode referensi tersebut lalu kirim ke tim IT/Support."
      }
    ],
    "faq": [
      { "q": "Pertanyaan umum?", "a": "Jawaban singkat dan jelas." }
    ]
  },
  "devDocs": {
    "summary": {
      "id": "Gambaran arsitektur sistem untuk developer...",
      "en": "System architecture overview for developers..."
    },
    "quickStart": {
      "prerequisites": ["Node.js 20+", "PostgreSQL 16+"],
      "commands": [
        { "label": { "id": "Install & Jalankan Backend", "en": "Install & Run Backend" }, "cmd": "cd backend && npm install && npm run dev" }
      ],
      "envVars": [
        { "name": "DATABASE_URL", "required": true, "purpose": { "id": "String koneksi database", "en": "Database connection string" } }
      ]
    },
    "architectureLayers": [
      {
        "layer": "Frontend (UI)",
        "tech": "React + TypeScript",
        "responsibility": { "id": "Tampilan antarmuka, validasi UX, dan error toast", "en": "User interface, UX validation, and error toasts" },
        "entryPath": "frontend/src/main.tsx"
      }
    ],
    "requestJourneys": [
      {
        "id": "login-flow",
        "title": { "id": "Alur Autentikasi & Login", "en": "Authentication & Login Flow" },
        "description": { "id": "Perjalanan request dari form login hingga verifikasi sesi.", "en": "Request lifecycle from login form to session verification." },
        "steps": [
          {
            "stage": "UI",
            "title": { "id": "Submit Form Login", "en": "Submit Login Form" },
            "detail": { "id": "Menonaktifkan tombol submit untuk cegah double-click lalu POST ke /api/auth/login", "en": "Disables submit button to prevent double-click and POSTs to /api/auth/login" },
            "file": "frontend/src/pages/Login.tsx",
            "lines": "18-52"
          }
        ]
      }
    ],
    "fileNotes": {
      "backend/src/server.ts": {
        "layer": "Backend",
        "role": { "id": "Titik masuk server HTTP, middleware security, rate-limit, dan error handler", "en": "HTTP server entrypoint, security middleware, rate limiting, and global error handler" },
        "keyHighlights": [
          { "symbol": "errorHandler", "lines": "45-78", "note": { "id": "Menangkap semua error, menulis log JSON lengkap + Correlation ID, dan mengirim pesan aman ke client.", "en": "Catches all errors, logs structured JSON + Correlation ID, and returns user-safe response." } }
        ]
      }
    },
    "apiEndpoints": [
      {
        "method": "POST",
        "path": "/api/orders",
        "auth": "Bearer JWT (Role: staff, admin)",
        "file": "backend/src/routes/orders.ts",
        "lines": "12-49",
        "summary": { "id": "Membuat pesanan baru dengan DB transaction & idempotency check", "en": "Creates a new order inside a DB transaction with idempotency protection" }
      }
    ],
    "bugRiskRadar": [
      {
        "severity": "High",
        "category": "Performance",
        "title": { "id": "Potensi lonjakan query saat export laporan besar", "en": "Potential query spike on large report exports" },
        "file": "backend/src/services/report.ts",
        "lines": "88-114",
        "why": { "id": "Jika data melebihi 50.000 baris, export sinkron bisa memicu timeout.", "en": "Above 50,000 rows, synchronous export may hit request timeout." },
        "mitigation": { "id": "Pindahkan ke background job/queue + streaming CSV.", "en": "Move to an async background worker + CSV streaming." }
      }
    ],
    "securityAudit": [
      {
        "check": { "id": "Server-side Auth & Anti-IDOR", "en": "Server-side Auth & Anti-IDOR" },
        "status": "PASS",
        "evidence": "backend/src/middleware/auth.ts:10-44"
      }
    ],
    "performanceAudit": [
      {
        "check": { "id": "Pagination di semua endpoint GET list", "en": "Pagination on all GET list endpoints" },
        "status": "PASS",
        "evidence": "backend/src/routes/orders.ts:14-31"
      }
    ],
    "loggingAndErrors": {
      "format": "Structured JSON",
      "correlationHeader": "X-Request-Id",
      "redactedFields": ["password", "token", "authorization", "apiKey", "otp"],
      "errorCodes": [
        {
          "code": "VALIDATION_ERROR",
          "httpStatus": 400,
          "userMessage": { "id": "Periksa kembali data yang Anda masukkan.", "en": "Please review the information you entered." },
          "devAction": { "id": "Cek field detail di log level WARN berdasarkan referenceId.", "en": "Inspect validation fields in WARN logs using referenceId." }
        }
      ]
    },
    "businessDecisions": [
      {
        "topic": { "id": "Persetujuan Transaksi > 50 Juta", "en": "Transaction Approval > 50M" },
        "decision": { "id": "Wajib 2 tingkat approval dan tidak boleh self-approve.", "en": "Requires 2-level approval and forbids self-approval." },
        "source": "docs/brd-clarified.md"
      }
    ]
  },
  "brdVisualGuide": {
    "roleAccessMatrix": [
      {
        "role": "Karyawan / Staff",
        "landingPage": "/ringkasan",
        "visibleMenus": ["Ringkasan", "Klaim saya", "Notifikasi", "Ganti password"],
        "visibleData": "Hanya melihat dan mengelola klaim yang dibuat oleh akun sendiri.",
        "hiddenRestricted": "Menu Persetujuan, Pembayaran, Semua klaim, Delegasi, seluruh menu Admin, dan URL klaim orang lain (server balas 404)."
      }
    ],
    "endToEndWalkthrough": [
      {
        "stepNumber": 1,
        "stage": "Pengajuan",
        "actor": "Karyawan",
        "title": "Karyawan Mengajukan Klaim & Unggah Struk",
        "screenshot": "screenshots/buat-klaim.png",
        "flowExplanation": "Penjelasan alur dari awal langkah ini hingga pemicu tahap berikutnya.",
        "visibleForRole": "Form input, pratinjau rute approval otomatis, tombol Simpan Draf & Ajukan.",
        "hiddenForRole": "Tombol keputusan approver, daftar klaim karyawan lain, dan menu pembayaran Finance."
      },
      {
        "stepNumber": 2,
        "stage": "Akses Mobile",
        "actor": "Karyawan",
        "title": "Pemantauan Status & Detail di Ponsel",
        "screenshots": ["screenshots/klaim-saya-ponsel.png", "screenshots/detail-ponsel.png"],
        "flowExplanation": "Penjelasan alur tampilan mobile untuk memantau status klaim dan mengunggah revisi.",
        "visibleForRole": "Ringkasan status, detail item, dan aksi pemilik klaim.",
        "hiddenForRole": "Menu approver, pembayaran, dan konfigurasi admin."
      }
    ]
  }
}
```
