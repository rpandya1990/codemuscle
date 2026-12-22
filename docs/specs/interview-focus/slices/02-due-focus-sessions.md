# Slice 02 — Revise due Interview focus problems

Status: verified-local, awaiting human review. Requirements and design are approved. The human pushed
slice 01 and explicitly requested the next slice ("I pushed changed, work on
next"). GitHub MCP verified feature/interview-focus at
296d39cd4c7c135910d185e00be141f44638e9a4; no PR exists for this branch.

## Acceptance and behavior

Scope: IF-05–IF-09 and the queue portion of IF-10.

- Session source defaults Entire library; optional Interview focus is persisted.
- Focus candidates are active, shortlisted, dated today or earlier, and match
  session topic/difficulty filters. Undated, future, archived, and nonfocus
  problems cannot enter through generation, manual additions, or replacement.
- Keep existing scoring/diversity, generation budget/count, and Entire library
  behavior. Focus replacement must fit remaining session minutes; manual-add
  capacity semantics remain as approved in design.md.
- Persist distinct generation empty reasons: empty active focus, none due,
  excluded by filters, or insufficient time. Clear the generation reason on a
  successful addition that creates an item. An idempotent existing-item addition
  is unchanged. Show an actionable no-replacement explanation with no mutation.
- Membership/schedule changes retain existing session items and scores; only
  future generation/addition/replacement eligibility changes.
- Old requests, sessions, and snapshots default source to Entire library; old
  snapshots default empty reason to null. No Practice any mode is introduced.

## Ownership and dependencies

- Backend SDE: apps/api/**, docs/api.md, docs/database.md. Migration 0016,
  queue enums/schemas/model, shared eligibility, queue service/errors, snapshot
  compatibility and backend tests.
- Frontend SDE: apps/web/lib/queues.ts, queue feature UI and queue tests only.
  Render source and empty explanations from saved response, not unsaved planner
  controls; preserve backend safe error messages with generic HTTP fallback.
- Root: progress, integration, migration verification, commit/PR handoff.
- Reviewer and QA: read-only independent review and acceptance validation.

Backend/frontend tasks may execute independently against the approved API
contract. No concurrent ownership of the same file. Root integrates a stable
diff before review and final validation.

## Validation and demo

Use focused RED/GREEN tests; backend policy/service/API/lifecycle tests for
eligibility matrix and reasons, source persistence, add/replace bypass
prevention, remaining capacity, item/history preservation, old backups, and
Entire library regressions. Web tests cover source default/selection, persisted
source display, all empty messages, and domain-error fallback behavior.
Run applicable full tests, lint/types, production build, and temporary
PostgreSQL migration up/down/default compatibility. No private DB writes.

Demo after migrations/restart: mark three problems in focus, with dates past,
future, and absent; generate focus and see only the due one. Demonstrate caught
up and invalid-add messages. Change planner controls after generation and
confirm the saved session source display stays accurate.

## Completion

Resolve review findings; record acceptance/test/migration evidence; exactly one
slice commit on the shared feature branch; prepare/update the PR draft and
pause for human review. The human handled slice 01 publication and authorized
continuation; this does not authorize agent push, rewritten history, or merge.

Final evidence: ../verification-slice-02.md. Backend 75 tests and web 31 tests;
static checks, build, PostgreSQL migration, reviewer APPROVE, and QA PASS.
