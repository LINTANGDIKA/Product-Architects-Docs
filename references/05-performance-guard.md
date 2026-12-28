# Engineering Guard: Performance (Fast Load & Safe Post)

Performance bugs rarely appear with 10 test rows but break production at 100,000
rows or concurrent traffic. Enforce both **Load (Read)** and **Post (Write)**
patterns during Phase 5 and audit them in Phase 6.

## A. Load Data (GET / Read / UI Rendering)

1. **Mandatory Pagination:**
   - Every list/collection endpoint MUST enforce pagination (cursor-based
     preferred for large/real-time datasets, or offset pagination with a hard
     `maxLimit`, e.g., default `20`, max `100`).
   - Strictly forbid unbounded `SELECT * FROM table` without `LIMIT`.
2. **Zero N+1 Queries:**
   - Never run a database query or external HTTP call inside a loop over query
     results. Use SQL `JOIN`, ORM eager loading (`include`/`select_related`), or
     batched `WHERE id IN (...)` queries.
3. **Field Projection (Select Only What Is Needed):**
   - Query and serialize only fields required by the view. Exclude large text
     blobs, audit JSON payloads, or sensitive fields from list endpoints.
4. **Database Indexing Plan (In Migrations):**
   - Explicitly add DB indexes for all foreign keys, `WHERE` filter columns,
     `ORDER BY` columns, and composite indexes matching real query patterns.
5. **Caching & Frontend Load Efficiency:**
   - Debounce search/filter inputs on the frontend (`250-400ms`) so typing does
     not fire an API request per keystroke.
   - Use request caching/deduplication (e.g., TanStack Query / SWR / HTTP
     `ETag` / `Cache-Control`) for read-heavy reference data.
   - Implement skeleton loaders, route/component lazy loading, and avoid
     rendering thousands of unvirtualized DOM rows at once.

## B. Post Data (POST / PUT / PATCH / DELETE)

1. **Anti-Double-Submit & Idempotency:**
   - **Frontend:** Immediately disable submit buttons and show an inline loading
     state while a mutation is in-flight.
   - **Backend:** Protect critical writes (orders, payments, registrations,
     approvals) with database `UNIQUE` constraints and/or an `Idempotency-Key`
     header so retries or double-clicks never create duplicate records.
2. **Atomic Transactions (ACID) & Concurrency Safety:**
   - Any write modifying multiple tables or dependent balances/inventory MUST run
     inside a single DB transaction (`BEGIN ... COMMIT / ROLLBACK`).
   - Guard shared counters/stock/balances against race conditions using atomic
     conditional updates (`UPDATE ... SET stock = stock - ? WHERE stock >= ?`)
     or row-level locking (`SELECT ... FOR UPDATE`).
3. **Offload Slow Side-Effects (Async / Background):**
   - Never block a POST response waiting on slow operations (email delivery,
     PDF/Excel export, image processing, slow third-party webhooks). Persist the
     primary record first, return fast (`201`/`202`), and process side-effects
     asynchronously with retry handling.
4. **Batch Writes & Strict Bounds:**
   - Use bulk/batch inserts instead of single-row inserts inside loops.
   - Enforce request body size limits and explicit timeouts on all DB/external
     calls.

## C. Verification Checklist (Record in Dev Docs)
During Phase 6, verify and document:
- [ ] All list endpoints enforce pagination & `maxLimit`
- [ ] No N+1 query patterns detected in services/controllers
- [ ] Migration/schema includes indexes for FKs & query filters
- [ ] Frontend search inputs debounced & submit buttons guarded against double-click
- [ ] Multi-table writes wrapped in DB transactions
- [ ] Critical POST flows handle idempotency / duplicate prevention
- [ ] Slow side-effects decoupled or bounded with timeouts
