# Slice 02 verification — due focus sessions

Scope: IF-05 through IF-09 and queue preservation in IF-10. This completes the
planned feature after slice 01's curation controls.

## Results

- Backend: 75 tests passed; Ruff clean; Pyright zero errors/warnings.
- Web: 31 tests passed; TypeScript, ESLint, and production build passed.
- PostgreSQL 16: upgrade 0015 to 0016, source/reason defaults, existing-session
  backfill, source/not-null/empty-reason constraints, queued item identity,
  recommendation score/reasons/status preservation, downgrade, and re-upgrade
  all passed against a disposable database with fictional data.
- Independent reviewer: APPROVE, no substantive findings.
- Independent QA: PASS, no defects found.
- Diff check: passed. No application database or private workspace was changed.

## Commands

```sh
UV_CACHE_DIR=/private/tmp/codemuscle-qa-uv uv run --no-sync --project apps/api pytest apps/api/tests -q
UV_CACHE_DIR=/private/tmp/codemuscle-qa-uv uv run --no-sync --project apps/api ruff check apps/api
UV_CACHE_DIR=/private/tmp/codemuscle-qa-uv uv run --no-sync --project apps/api pyright
pnpm test
pnpm typecheck
pnpm lint
pnpm build
git diff --check
```

Root's migration script used the installed Alembic/SQLAlchemy environment,
`postgres:16-alpine`, a random loopback port, and no application volumes. It
inserted fictional pre-0016 queue items, applied the migration, checked default
values and invalid-value rejection, checked unchanged legacy items, downgraded,
and upgraded again. The disposable container is removed after verification.

## Acceptance evidence

- Generation defaults to Entire library; source and initial empty explanation
  persist across retrieval and backup/restore.
- Focus generation and manual additions reject nonfocus, future-dated,
  undated, archived, topic-mismatched, and difficulty-mismatched problems.
- Focus sessions use existing ranking/budget/count and do not add filler.
- Empty focus, none due, filtered out, and insufficient time are distinct.
- Successful new additions clear the initial generation reason; already-present
  additions are idempotent even after later membership/date changes.
- Existing item IDs and stored scores persist when membership, priority, or
  revision dates change. Removing all items does not resurrect an old empty
  generation explanation.
- Focus replacements enforce the shared eligibility rule and remaining-time
  accounting, including postponed items; failures retain the original item.
- HTTP coverage verifies invalid source 422, persisted defaults, domain 409
  explanations, and legacy Entire library behavior.
- Current snapshots retain source/reason; older snapshots without those fields
  restore Entire library/null.
- Planner defaults to Entire library. Source shown with the generated queue
  comes from its response even after planner controls change.
- All focus empty explanations and generic later-empty text render. Structured
  domain errors remain actionable; blank, malformed, or unreadable errors use
  the generic HTTP fallback.

## Changed components

- Backend queue schemas/service, shared eligibility, domain errors, queue model,
  migration 0016, snapshot compatibility, and service/API/lifecycle tests.
- Web queue client, planner/queue display, and queue UI/client tests.
- API/database documentation and feature plan/progress/handoff records.
- No library/topic controls or unrelated files changed in this slice.

## Limits and deployment

No live-browser end-to-end session was run. Date handling, manual-add capacity,
and current Entire library selection behavior retain the approved existing
semantics. Candidate ranking still loads matching problems in application
memory, as before; shared pure eligibility prevents divergent focus checks.

Apply migrations before using the new backend. The normal `make restart`
lifecycle applies migrations and rebuilds/restarts the application. Agent push
and merge remain unauthorized; the human handled slice 01 publication.
