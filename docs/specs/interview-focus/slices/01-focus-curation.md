# Slice 01 — Curate the Interview focus list

Status: verified-local, preparing human review. Governing documents: ../requirements.md, ../design.md,
and ../plan.md. Scope: IF-01–IF-04 and problem-state preservation in IF-10.

## Behavior

- Persist membership independent of priority; old/new problems default false.
- Toggle per card and edit form; priority 1–5, with 5 highest.
- Filter focus alongside existing filters; fully load matching pages and show
  accurate counts without silent truncation.
- Select current page/individual cards; reset on page/filter changes; atomic
  explicit Add/Remove focus; retain selection when mutation fails.
- Preserve progress, dates, topic dropdown, and Entire library queue behavior.
- Preserve membership in exports/backups and restore older snapshots with
  false for absent membership.

## Ownership

Backend SDE: apps/api source, migration, tests; docs/api.md and docs/database.md.
Frontend SDE: apps/web problem library, problem client, and focused tests.
Root: plan/progress, integration, staged diff and commit, PR draft/handoff.
Reviewer and QA: independent read-only review and validation of stable diff.

## Tests and demonstration

Use existing pytest, Vitest, Ruff/Pyright, ESLint/TypeScript. Add focused
RED/GREEN tests for new behavior; exercise atomic failures, combined filters,
complete paging guards, selection reset, saved-but-refresh-failed states,
legacy backup restoration, and unchanged problem history. Attempt migration
verification using temporary PostgreSQL without touching private app data.

Demo after restart/migration: toggle focus, reload, edit priority, filter focus,
select only current-page problems, bulk-remove, and check preserved history.

## Completion and handoff

All applicable acceptance evidence and review findings recorded; limitations
explicit; one scoped local commit plus PR draft. Pause for human review and
publication authorization before slice 02. No push or merge is authorized.

Verification: ../verification.md. Independent reviewer APPROVE; QA PASS.
