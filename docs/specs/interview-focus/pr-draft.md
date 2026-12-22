# Add Interview focus curation and priority editing

Large problem libraries can now be narrowed to a persistent Interview focus
list. Add/remove problems individually or through atomic page-scoped bulk
actions, combine the focus filter with existing filters, and edit priority
without resetting revision progress. Complete-list loading keeps matching
counts and browser pages accurate beyond the first server page.

The migration defaults existing problems outside focus. Exports and backups
preserve membership, and older backups restore it as false. This first slice
does not yet add focus-only daily sessions; that follows after human review.

Validation: 64 backend and 20 web tests; Ruff/Pyright, ESLint/TypeScript, and
production build pass. PostgreSQL upgrade/backfill/defaults/constraints,
downgrade, and re-upgrade passed using disposable fictional data. Independent
review approved; QA passed. No live-browser end-to-end session was run.

Specs: [requirements](requirements.md), [approved design](design.md),
[plan](plan.md), and [verification](verification.md).

Publication pending human approval; no PR exists yet. Proposed shared branch:
`feature/interview-focus`. Merge remains manual.
