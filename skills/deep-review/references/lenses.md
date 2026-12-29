# Review lenses

Ask each question of the changed code. A "yes, and it's handled" needs a line reference; a "no" may be a finding.

## Correctness and edge inputs
- Links and actions in the UI that point at resources which may not exist for some rows (a file that was never stored, a deleted parent).
- Identity of untrusted senders: matching on a display string (From header, filename) instead of the verified address or ID lets a forged value through.
- Does the code do what the spec/commit says for the normal case? Trace one real input through it.
- Empty, null/undefined, zero, negative, very large, duplicate, unicode, whitespace-only inputs?
- Off-by-one: ranges, pagination, inclusive/exclusive dates, last element.
- Dates and times: timezone (server TZ vs UTC vs user TZ), DST, date-only vs datetime, parsing ambiguous formats (DD/MM vs MM/DD).
- Money/decimals: float vs decimal, rounding, currency formatting, sign conventions.
- Type coercion: string IDs vs numbers, `"0"`/`"false"` truthiness, JSON parse of untrusted input.
- Does every branch return/resolve? Unawaited promises? Swallowed rejections?
- Changed function signature or return shape: are all callers updated?

## Data integrity and migrations
- Does every model/ORM change have a migration, and does the migration match the model exactly (types, nullability, defaults, lengths, unique keys, indexes, FKs, ON DELETE)?
- Prod vs test schema drift: do tests build the schema from models (sync) while prod uses migrations? Then tests can't catch a migration mismatch — check by hand.
- Migration order: numbered/versioned correctly, no gaps or duplicates, depends only on earlier ones.
- Existing rows: adding NOT NULL without default, changing types, backfills — what happens to data already there? Locking/long-running ALTER on big tables?
- Reversibility: can it be rolled back? If not, is that stated and is the release order safe?
- Must the migration run before the code ships (new table/column read by new code), or after (code stops using a column before it's dropped)?
- Transactions: multi-row writes atomic? Partial failure leaves consistent state?
- Unique constraints backing any dedupe logic, or is dedupe check-then-insert (racy)?
- Cascades: does a delete remove more than intended?
- Records the system creates automatically: near-duplicates when part of the key is null; leftovers when a re-run changes the key; can the user edit or remove them; how weak is the creation gate (try common values such as years against a "found in the text" check)?

## Concurrency and idempotency
- Ordering: does processing order (queue, ids, newest-first listings, backfills) differ from event time? What decides "newest" when several events share a date?
- Can two requests/workers/hosts run this at once? Multi-instance deploy, cron overlap, retries.
- Claims/locks: atomic (conditional update, unique key) or check-then-act?
- Stuck state: what releases a claim if the process dies mid-way? Timeouts based on whose clock?
- Is every externally triggered operation idempotent under retry (same request twice → same result, no duplicates)?
- Re-processing: does running it again replace or duplicate prior output?
- Shared mutable state in module scope?

## Error handling and retries
- What happens on each failure: network, timeout, 4xx, 5xx, malformed response, DB error, disk full?
- Transient vs permanent errors distinguished? Permanent ones retried forever? Transient ones dropped?
- Retry with backoff and a cap? Retry storms on a dependency outage?
- Errors surfaced to the user/caller with a useful message, without leaking internals?
- Does a failure in a non-essential step (advisory check, notification) block the essential path?
- Cleanup in `finally` (temp files, handles, locks)?

## Security and privacy
- Real data as "examples": when the repo has real samples or fixtures from production (git-ignored folders, expected-output files), search the diff for their values (in every number format) without printing them. Prompts, comments and test literals often copy them.
- Secrets: hardcoded, committed, logged, put in error messages, sent to third parties, baked into images, stored in plain text in the DB?
- PII/sensitive data in logs, error strings, stored error columns, analytics, test fixtures, sample files in git. Database driver errors often embed the SQL with its parameter values: treat a DB `err.message` as sensitive.
- Injection: SQL (raw queries, `literal`), shell (`exec` with interpolation — prefer `execFile` + args, secrets via stdin), path traversal, header injection, prompt injection from untrusted documents into an LLM.
- AuthN/AuthZ: who can call each new endpoint? Is it exposed beyond where it's meant to be (public route, LAN, proxy bypass)?
- Upload handling: size limits, content-type checks, served back with safe headers (`Content-Disposition`, `nosniff`)?
- Untrusted input reaching file paths, regexes (ReDoS), deserializers.
- Dependencies added: maintained, needed, pinned via lockfile?

## External calls
- Timeout set on every HTTP/SDK/subprocess call? What does a hang do to the caller (blocks a worker, a cron, a request)?
- Rate limits and quotas: batch/backfill paths that could burst? Backoff on 429?
- Cost: per-call price × expected volume, including retries and re-processing. Any unbounded loop that spends money?
- Data sent out: only what's needed? Does the provider train on it (tier/terms)?
- Vendor lock-in: provider-specific code contained behind an interface if the design says so?
- Response validated against a schema before use?

## Deploy and rollback
- New env vars/config/secrets: listed, with defaults or a clear failure when missing? Added to every host/environment before release?
- Does the deploy ship config (compose, env files, secrets) or only the image? Auto-updaters (WUD, Watchtower) and image rollouts keep the old container config, so new env vars or compose changes need a separate config deploy.
- Migrations: which are already applied in prod? Repo files are not prod state; the checklist should start by checking it.
- Release order across services, migrations and consumers. Does merge == deploy (auto-deploy on main)?
- Kill switch: can the new behaviour be turned off without a redeploy (env flag, unset config)?
- Rollback: does pinning an older tag stick, or will an auto-updater redeploy the newer one (then revert the merge)? If the new image is rolled back, does the old code still work with the new schema/data?
- Build changes: Dockerfile, base image, system packages, CI workflow — does the image still build and include what runtime needs?
- Multi-host: does anything assume a single instance (local files, in-memory state, local cron)?

## Tests
- Do tests exercise the changed code path, or only neighbours? Map each risky change to a test.
- Do mocks/fakes remove the very risk (mocked DB hides SQL dialect issues, mocked HTTP hides timeouts, sync() hides migration drift)?
- Assertions specific enough to fail when the behaviour breaks?
- Edge cases from the lenses above covered? Failure paths covered, not just happy path?
- Fixtures synthetic (no real personal data)?
- Do the suites pass now? Any skipped/conditional tests that silently don't run in CI?

## Operability
- When this fails in prod, how does anyone find out? Log line, status column, UI state, alert?
- Logs: enough to debug (ids, status codes) without sensitive content?
- Failed items visible and retryable by the user, or silently stuck?
- Background work: observable progress, bounded queue, no tight error loops spamming logs?

## Scope discipline
- Changes to existing behaviour made for an earlier, wider scope: when scope is later narrowed, are those changes reverted (e.g. rules removed because a new feature took them over)?
- Docs and release notes that promise a user action (rename, delete, undo): does the control actually exist in the UI?
The goal is a tight first scope that works end to end, expanded one case at a time. Flag:
- **Speculative generality**: abstractions, plugin points, config options, or parameters with one user and no stated need.
- **Special-case machinery**: bespoke code paths for one input, flags that fork behaviour, "snowflake" handling that should be data or should wait.
- **Beyond stated scope**: features, sources, providers, UI, or endpoints the spec/request didn't ask for (compare against the spec's goals and non-goals).
- **Unproven breadth**: support for many cases (banks, formats, providers) without evidence each one works — prefer one proven case.
- Dead code, unused exports, leftover debug paths.
Report each as a finding (usually Minor or Important) with the file, and summarise in "Scope check". Note when the design explicitly calls for an abstraction — then it isn't creep.
