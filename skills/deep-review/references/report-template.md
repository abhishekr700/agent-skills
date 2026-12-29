# Report template

Copy this structure exactly. Keep each finding to 3–4 lines.

```
Verdict: Ready with fixes — one migration mismatch and a missing env var step.

## Findings
### Critical
None

### Important
1. `db-migrations/sql/V4__orders.sql:12` — `orders.note` is `VARCHAR(255) NOT NULL` but the model allows null.
   Failure: creating an order without a note works in tests (schema synced from models) and fails in prod with "Column 'note' cannot be null".
   Fix: make the column `NULL` in V4 (not yet applied anywhere) or default it in the model.

### Minor
1. `services/sync.js:40` — fetch to the partner API has no timeout.
   Failure: partner hangs → the hourly job never finishes and the next run overlaps it.
   Fix: pass `AbortSignal.timeout(30000)`.

## Scope check
- In scope: order notes (spec §2), API + UI field.
- Beyond scope: `services/notes/providers/` registry with one provider (`services/notes/index.js:5`) — spec asks for plain text notes only.

## Release checklist
1. Run V4 on prod before merging (merge auto-deploys).
2. Add `PARTNER_API_KEY` to the env file on every host.
3. Merge; watch logs for "sync complete" on the next run.
4. Rollback: revert the image; V4 is additive, old code ignores the column.

## Not verified
- V4 not applied to a real MariaDB (no throwaway instance available).
- Partner API behaviour on 429 (no docs, no test).
```
