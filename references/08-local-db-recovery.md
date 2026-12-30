# On-Demand Runbook: Safe Local XAMPP / MariaDB Recovery

Load this runbook **ONLY** when a local PHP / Laravel / XAMPP MariaDB server
fails to start (e.g., *"MySQL shutdown unexpectedly"*). **NEVER run these
steps proactively or silently without user consent.**

---

## Non-Negotiable Safety Guardrails (STRICT)

1. **NEVER Modify Host DB Files Silently:** `C:\xampp\mysql\data\` holds ALL
   local databases on the user's machine—not just the current project. You MUST
   show the log diagnosis and obtain **explicit user approval** before moving or
   changing any file in `mysql/data/`.
2. **NEVER LIST (Data-Loss Red Lines):**
   - **NEVER** delete, move, rename, or overwrite **`ibdata1`**,
     **`ib_logfile0`**, **`ib_logfile1`**, or any application database folder
     inside `mysql/data/`.
   - **NEVER** blindly copy `C:\xampp\mysql\backup\*` over `mysql/data/`
     (commonly found in unsafe tutorials—overwriting `ibdata1` destroys InnoDB
     tablespaces permanently!).
   - **NEVER** use `rm` / `Delete` during recovery—always **`MOVE`** targeted
     corrupt log files to a timestamped quarantine folder outside `data/`.
3. **Verify MariaDB Is Fully Stopped** before touching any file in `data/`.

---

## Step 1 — Read-Only Log Diagnosis (Mandatory First Step)

Read the tail of the error log (Windows default: `C:\xampp\mysql\data\mysql_error.log`)
and classify the exact failure BEFORE proposing any action:

| Log Symptom / Pattern | Root Cause | Allowed Action |
| :--- | :--- | :--- |
| `Can't start server: Bind on TCP/IP port` / port `3306` in use | Port conflict (another MySQL/MariaDB/Docker instance holds 3306) | Identify conflicting process or change port in `my.ini`. **DO NOT touch `mysql/data/`.** |
| `Aria engine: log initialization failed` (or `aria_log` sequence mismatch) **AND** no InnoDB corruption | Unclean shutdown corrupted MariaDB's internal Aria system log (InnoDB app data is intact) | Eligible for **Safe Aria Log Recovery** (Steps 2–5 below). |
| Any `InnoDB: Database page corruption`, `InnoDB: Tablespace`, or `InnoDB: Assertion failure` | InnoDB storage engine crash | **HARD STOP.** Do NOT use the Aria procedure. Report exact log lines to the user and recommend read-only recovery (`innodb_force_recovery` + `mysqldump`) only after a full backup. |
| Unknown / other error | Unclassified | Report exact log excerpt to the user and stop. Do not guess. |

---

## Step 2 — Dry-Run Verification on an Isolated Copy (Strongly Recommended)

When the log confirms **`Aria engine: log initialization failed`** (and NO InnoDB error):
1. Copy `C:\xampp\mysql\data\` to a temporary isolated directory (e.g., outside
   `C:\xampp\mysql\data\`).
2. In the **copy only**, move `aria_log.00000001` (any `aria_log.*`) and
   `aria_log_control` out of the copy folder.
3. Boot `mysqld.exe` temporarily pointing `--datadir` to the **copy** on a
   non-conflicting test port (e.g., `3307`) and verify MariaDB starts cleanly and
   application tables remain readable, then shut down the test `mysqld.exe`
   cleanly and remove the temporary test copy.

---

## Step 3 — HARD STOP: Ask User Approval & Create Full Verified Backup

Present to the user:
1. Exact error line found in `mysql_error.log`
2. Result of the isolated dry-run test (if run)
3. Exact backup destination path and exact filenames to be **moved** (never
   deleted): `aria_log.*` and `aria_log_control`

Wait for explicit confirmation. Once approved:
- Confirm no `mysqld.exe` process is running.
- Create a **full timestamped backup** of `C:\xampp\mysql\data\` (e.g.,
  `C:\xampp\mysql\data_backup_YYYYMMDD_HHMMSS\`) and verify file count /
  presence of `ibdata1` in the backup.

---

## Step 4 — Quarantine Aria Log Files (MOVE Only)

Move **ONLY** these files from `C:\xampp\mysql\data\` into a separate quarantine
folder (e.g., `C:\xampp\mysql\aria_quarantine_YYYYMMDD_HHMMSS\`):
- `aria_log.*` (e.g., `aria_log.00000001`)
- `aria_log_control`

Double-check that `ibdata1`, `ib_logfile0`, `ib_logfile1`, and all database
subfolders remain untouched.

---

## Step 5 — Start MariaDB & Verify Health

1. Ask the user to click **Start** on MySQL in XAMPP Control Panel (or verify
   startup). MariaDB automatically recreates fresh `aria_log.*` and
   `aria_log_control` files.
2. Check the tail of `mysql_error.log` to confirm `ready for connections` with
   zero InnoDB errors (and note any self-repaired system tables like
   `proxies_priv` transparently to the user).
3. Run a quick read-only query (`SHOW DATABASES;` / `php artisan migrate:status`)
   to confirm project data is intact.

---

## Prevention Guidance (Include in PHP / XAMPP Project READMEs)

- Always click **Stop** on MySQL in XAMPP Control Panel before shutting down or
  restarting Windows (force-killing `mysqld.exe` is the #1 cause of Aria log
  corruption).
- Never use XAMPP for production; use a dedicated MariaDB LTS / PostgreSQL
  service with automated backups.
