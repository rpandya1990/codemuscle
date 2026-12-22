# Interview focus — implementation plan

Requirements and design are human-approved. Root owns planning, commits,
publication, and review checkpoints. Specialists do not commit or publish.

## PR grouping and handoffs

Use one shared PR for two closely related sequential slices, retaining exactly
one commit per slice. After slice 01 is independently reviewed and verified,
prepare its commit and PR handoff and pause for explicit human slice approval.
Slice 02 starts only after approval; no manual merge is required between these
shared-PR slices. Push/publication requires separate human authorization; none
has been given. Never merge automatically. If publication remains unauthorized,
hand off the verified local commit and PR draft and pause.

Preserve pre-existing uncommitted topic dropdown changes. Snapshot their
baseline before editing, and exclude that pre-existing work from this slice's
commit. Do not overwrite or reset unrelated working changes.

## Slice 01 — Curate the focus list

- Acceptance: IF-01, IF-02, IF-03, IF-04, and the problem-state preservation
  portion of IF-10.
- Outcome: persistent card/edit membership, editable priority, combined focus
  filter/count, and explicit page-scoped atomic bulk actions.
- Backend owner: SDE backend. Problem model/schema/service/routes, dedicated
  membership migration, backup defaults and export field, backend tests and
  associated API/database documentation. Queue source/empty reason migration
  waits for slice 02; separate additive revisions preserve the approved model.
- Frontend owner: SDE frontend. Problem clients/types, complete-list paging
  helper, library controls/selection/error states, focused web regression tests.
  Preserve the existing topic dropdown and its tests.
- Backend/frontend may run independently against the approved HTTP contracts;
  file scopes do not overlap. Root integrates before validation.
- Non-goals: no queue source or due-only selection yet; no scheduling changes.
- Validation: focused RED/GREEN tests; backend unit/API/lifecycle coverage;
  full applicable backend/web suites, lint and types; migration verification
  against temporary PostgreSQL if available; independent reviewer and QA.
- Demo: restart app with migration applied, mark a problem in focus, edit its
  priority, reload, filter focus, bulk-remove selected problems on one page,
  and verify attempts/dates are unchanged. Existing queue remains unchanged.
- Completion: acceptance tests pass, review findings resolved, verification
  limitations recorded, exactly one scoped local commit and PR draft, human
  handoff. Publication only when authorized.

## Slice 02 — Revise due focus problems

- Dependency: approved slice 01 handoff on shared branch, no unapproved
  requirement/design changes.
- Acceptance: IF-05 through IF-09 and the remaining queue portion of IF-10.
- Scope: persisted source and empty reason migration, shared eligibility,
  focus generation/add/replace, structured queue errors, source selector and
  empty explanations, session/lifecycle compatibility and tests.
- Validation: date/null/future/archive/filter matrix, empty-reason precedence,
  no-filler and budget behavior, existing session preservation, add/replacement
  consistency, Entire library regressions, migration and backup compatibility,
  web flows, reviewer and QA.
- Demo: generate focus with due/future/nonfocus examples, confirm only due focus
  problems appear, then demonstrate caught-up and invalid-add explanations.
- Completion: same verified commit/PR/human checkpoint as slice 01.

## Working rules

Use tdd-workflow for scoped behavioral changes. Route implementation defects
to SDE; involve Architect only for a concrete approved-design flaw. Root reads
review and QA evidence against a stable diff before committing. Preserve a
baseline of unrelated changes for selective staging and verification.
