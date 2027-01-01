# Phase 7 Reference: Documentation Manifest Schema & Script Security

Before invoking `build_user_ppt.py` and `build_dev_docs.py`, generate
`<project_root>/docs/.docs-manifest.json` adhering to this schema.

## Strict Grounding Rules
1. **No Hallucinated Line Numbers:** Every `file` and `lines` entry in
   `devDocs` MUST come directly from `<project_root>/docs/.scan-report.json`
   produced by `scan_codebase.py` (or verified file reads).
2. **Never Copy-Paste Raw Code Into JSON (Save Tokens):** `build_dev_docs.py`
   reads the exact `lines` range straight from disk (read-only & XSS-escaped)
   and displays the real code block **FIRST**, followed by your explanation
   underneath. Only specify accurate `lines` ranges!
3. **Two Explanation Modes (`devDocs.explanationMode`):**
   - `"flow"` (default, token-efficient): bundle the logic block via
     `keyHighlights[].lines` + concise `note` + optional `flowSteps`.
   - `"line-by-line"` (opt-in, higher token cost): populate `lineNotes` for
     selected core files explaining lines individually.
4. **Focus Folder Tree (`devDocs.authoredFiles`) + Zero Dead Links:** List
   files created/edited by the AI in `devDocs.authoredFiles`. `build_dev_docs.py`
   automatically unions `authoredFiles` with EVERY file referenced in
   `fileNotes`, `requestJourneys`, `apiEndpoints`, `bugRiskRadar`, `audits`,
   and `architectureLayers` so no clickable source pill ever dead-ends.
5. **Full Bilingual Parity:** Provide both Bahasa Indonesia (`id`) and English
   (`en`) for all narrative fields in `devDocs`.
6. **Honest Bug & Risk Radar:** Merge automated static findings from
   `.scan-report.json` with architectural/business risks you identified.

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
    "heroScreenshot": "screenshots/ringkasan.png",
    "overview": [
      "Ringkasan masalah yang diselesaikan aplikasi",
      "Manfaat utama bagi pengguna",
      "Target pengguna / role yang didukung"
    ],
    "roles": [
      { "name": "Admin", "permissions": "Kelola pengguna, master data, dan laporan", "boundary": "Tidak dapat membuka detail transaksi operasional / approve" },
      { "name": "Staff", "permissions": "Input dan pantau status pengajuan", "boundary": "Hanya melihat data sendiri; akses data orang lain ditolak server" }
    ],
    "features": [
      {
        "title": "Nama Fitur",
        "summary": "Penjelasan singkat manfaat fitur untuk user non-teknis",
        "screenshot": "screenshots/buat-klaim.png",
        "steps": ["Langkah 1...", "Langkah 2...", "Langkah 3..."]
      }
    ],
    "userJourney": [
      { "step": "1. Login", "detail": "Masuk menggunakan akun terdaftar" },
      { "step": "2. Buat Pengajuan", "detail": "Isi formulir & unggah dokumen" }
    ],
    "governance": [
      "Anti self-approval & pemisahan tugas (penyetuju berbeda dari pembayar)",
      "Audit log permanen tidak bisa diubah atau dihapus dari aplikasi"
    ],
    "scopeAndBoundaries": [
      "Cakupan v1: alur inti, audit log, dan ekspor laporan",
      "Di luar cakupan v1: integrasi ERP/bank otomatis & notifikasi email"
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
    "explanationMode": "flow",
    "authoredFiles": [
      "backend/src/server.ts",
      "backend/src/routes/orders.ts",
      "frontend/src/pages/Login.tsx"
    ],
    "summary": {
      "id": "Gambaran arsitektur sistem untuk developer...",
      "en": "System architecture overview for developers..."
    },
    "demoAccounts": {
      "defaultPassword": "demo-password-2026",
      "note": {
        "id": "Akun contoh dari seeder lokal. Hanya untuk development/portofolio; seeder ditolak di produksi.",
        "en": "Local seeder accounts for development/portfolio only; seeder refuses to run in production."
      },
      "accounts": [
        {
          "role": "Staff",
          "email": "staff@example.test",
          "password": "demo-password-2026",
          "purpose": { "id": "Uji pengajuan & revisi", "en": "Test submission & revision flows" }
        }
      ]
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
          {
            "symbol": "errorHandler",
            "lines": "45-78",
            "note": { "id": "Menangkap semua error, menulis log JSON lengkap + Correlation ID, dan mengirim pesan aman ke client.", "en": "Catches all errors, logs structured JSON + Correlation ID, and returns user-safe response." },
            "flowSteps": [
              { "id": "Buat kode referensi unik ERR-XXXX", "en": "Generate unique referenceId ERR-XXXX" },
              { "id": "Catat log JSON dengan redaction field sensitif", "en": "Write redacted structured JSON error log" },
              { "id": "Kirim pesan ramah user + referenceId ke frontend", "en": "Return user-safe message + referenceId" }
            ]
          }
        ],
        "lineNotes": [
          { "line": 45, "endLine": 47, "note": { "id": "(Opsional — hanya diisi jika user memilih mode line-by-line)", "en": "(Optional — populate only when user chooses line-by-line mode)" } }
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
    "background": [
      "Paragraf 1: masalah bisnis yang terjadi sebelum aplikasi ini ada (mis. proses manual, rawan kesalahan wewenang, sulit diaudit).",
      "Paragraf 2: mengapa solusi aplikasi ini dibangun untuk menjawab kebutuhan organisasi."
    ],
    "roleAccessMatrix": [
      {
        "role": "Karyawan (Employee)",
        "visibleMenus": ["Ringkasan", "Klaim saya (badge revisi)", "Notifikasi", "Tema & Akun"],
        "visibleData": [
          "Melihat statistik & daftar klaim milik akun sendiri.",
          "Membuat draf, mengajukan klaim, unggah struk, revisi, dan batalkan klaim sendiri sebelum disetujui."
        ],
        "hiddenRestricted": [
          "Menu Persetujuan, Klaim tim / Semua klaim, Pembayaran, & Delegasi",
          "Seluruh menu Admin (Pengguna, Departemen & kategori, Batas nominal, Audit log)",
          "Akses URL klaim milik karyawan lain (ditolak server HTTP 404)"
        ]
      }
    ],
    "flowchart": {
      "intro": "Alur proses bisnis inti beserta titik keputusan dan cabang pengecualian (tanpa detail teknis/ERD).",
      "caption": "Diagram 1 — Flowchart Alur Proses Bisnis",
      "nodes": [
        { "type": "start", "label": "Mulai: Pengajuan Baru" },
        {
          "type": "process",
          "label": "Isi Data & Unggah Bukti",
          "actor": "Karyawan",
          "branch": { "label": "Simpan / Batal", "target": "Draf / Dibatalkan", "tone": "neutral" }
        },
        {
          "type": "process",
          "label": "Persetujuan Atasan",
          "actor": "Manager",
          "nextLabel": "Setujui",
          "branch": { "label": "Revisi / Tolak", "target": "Perlu Revisi / Ditolak", "tone": "danger" }
        },
        {
          "type": "decision",
          "label": "Total > Batas?",
          "nextLabel": "Ya (> Batas)",
          "branch": { "label": "Tidak", "target": "Lewati Direktur -> Siap Bayar", "tone": "accent" }
        },
        { "type": "end", "label": "Selesai: Dibayar" }
      ],
      "explanations": [
        "Jalur utama: jelaskan urutan dari mulai sampai selesai.",
        "Titik keputusan: jelaskan kondisi percabangan nominal/aturan bisnis.",
        "Jalur pengecualian: jelaskan cabang Revisi, Tolak, atau Batal."
      ]
    },
    "sequenceDiagram": {
      "intro": "Urutan interaksi bisnis antar peran dan sistem (level aktor/proses bisnis, bukan class/SQL).",
      "caption": "Diagram 2 — Sequence Diagram Interaksi Peran & Sistem",
      "actors": ["Karyawan", "Portal Aplikasi", "Manager", "Finance", "Direktur"],
      "messages": [
        { "from": "Karyawan", "to": "Portal Aplikasi", "label": "Ajukan data & bukti", "style": "solid" },
        { "from": "Portal Aplikasi", "to": "Manager", "label": "Notifikasi antrean baru", "style": "dashed" },
        { "from": "Manager", "to": "Portal Aplikasi", "label": "Setujui / Revisi / Tolak", "style": "solid" },
        { "from": "Portal Aplikasi", "to": "Direktur", "label": "Eskalasi persetujuan", "style": "dashed", "condition": "Jika Total > Batas Nominal" }
      ],
      "explanations": [
        "Langkah 1-2: sistem memvalidasi aturan dasar dan mengunci rute persetujuan sebelum meneruskan ke approver.",
        "Langkah 3-4: setiap keputusan tercatat di audit log dan eskalasi otomatis berjalan sesuai batas wewenang."
      ]
    },
    "endToEndWalkthrough": [
      {
        "stepNumber": 1,
        "stage": "Pengajuan",
        "actor": "Karyawan",
        "title": "Karyawan Mengajukan Klaim & Unggah Struk",
        "screenshot": "screenshots/buat-klaim.png",
        "flowExplanation": [
          "Isi judul, item biaya, & unggah struk (JPG/PNG/PDF maks. 5 MB, usia <= 30 hari).",
          "Sistem otomatis menampilkan pratinjau rute approval berdasarkan total nominal.",
          "Klik Ajukan klaim -> rute dikunci dan masuk ke antrean Atasan langsung."
        ],
        "visibleForRole": [
          "Sidebar: Ringkasan, Klaim saya, Notifikasi, dan Akun",
          "Form multi-item, unggah struk, pratinjau rute, Simpan draf & Ajukan klaim"
        ],
        "hiddenForRole": [
          "Menu Persetujuan, Pembayaran, Delegasi, & seluruh menu Admin",
          "Tombol keputusan approver & data klaim milik karyawan lain"
        ]
      }
    ],
    "closing": {
      "summary": [
        "Ringkasan penutup sebagai dasar kesepakatan bisnis dan acuan UAT."
      ],
      "boundaries": [
        "Batasan cakupan rilis v1 dan catatan kesiapan produksi."
      ]
    }
  }
}
```
