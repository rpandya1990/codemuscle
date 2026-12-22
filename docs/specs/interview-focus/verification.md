# Slice 01 verification

Scope: IF-01–IF-04 and problem-state preservation in IF-10. Queue source and
due-only selection remain slice 02, pending the slice 01 human review checkpoint.

## Results

- Backend: 64 tests passed. Ruff passed. Pyright: zero errors/warnings.
- Web: 20 tests passed. TypeScript, ESLint, and Next.js production build passed.
- PostgreSQL 16: root verified upgrade from 20260912_0014 with existing fictional
  rows, false backfill, raw-insert database default, null rejection, retained
  priority/attempt counts/dates/notes, downgrade, and re-upgrade.
- Exact feature-only source: all 20 web tests and TypeScript passed in a
  temporary copy excluding the pre-existing uncommitted topic dropdown changes.
- Independent reviewer: APPROVE after the pending-mutation stale-edit defect
  was fixed and covered by a delayed-request regression.
- Independent QA: PASS. No unresolved acceptance defects reported.

## Commands and evidence

Backend checks used existing tooling without dependency installation:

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

Migration verification used a disposable `postgres:16-alpine` container with
fictional data, no application volumes, and a randomly assigned loopback port.
The pre-feature schema was upgraded through all existing migrations, then the
new migration was exercised up/down/up. The temporary container is removed
after verification. No application database or workspace data was changed.

Exact commit-scope verification used the installed Vitest and TypeScript
binaries directly in a temporary source copy. The source copy includes all
feature changes but retains HEAD's earlier topic text field and associated
tests, while the actual working tree retains the user's newer topic dropdown.
Both the working tree and feature-only copy passed all 20 web tests. This
checks that the slice commit is independently valid and does not absorb the
pre-existing dropdown work.

## Acceptance coverage

- Persistent defaults, individual focus changes, and PATCH omission/null.
- Combined membership/topic/difficulty/archive filters and matching totals.
- Atomic bulk success, duplicate IDs, missing IDs, and request limits.
- Priority and focus edits preserve real attempt history, mastery, and dates.
- Membership survives current snapshots; old snapshots default it false.
- JSON/CSV/XLSX exports include membership.
- Complete-list paging advances with consistent filters and rejects incomplete
  results or changed totals rather than claiming a complete count.
- UI edit priority/membership, bulk curation, selection retention on save
  failure, filter selection reset, and saved-but-refresh-failed state.
- Pending-save action guards prevent stale membership from an early Edit.
- Existing topic dropdown regression tests pass in the working tree.

## Limits

No live-browser end-to-end session was run. Complete-list loading retains the
documented memory and cross-request snapshot-isolation limits. Initial focus
membership is false, so users must curate their shortlist. The due-only focus
queue feature is not included in this slice.
