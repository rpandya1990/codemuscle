# Add Interview focus curation and due-only revision sessions

Large problem libraries can now be narrowed to a persistent Interview focus
list. Add/remove problems individually or through atomic page-scoped bulk
actions, combine the focus filter with existing filters, and edit priority
without resetting revision progress. Complete-list loading keeps matching
counts and browser pages accurate beyond the first server page.

Session planning now offers Entire library or Interview focus. Focus sessions
include only active shortlisted problems due today or earlier, honor topic and
difficulty filters, and explain empty results without adding unrelated filler.
Manual additions and replacements obey the same eligibility rules; replacements
respect the remaining time budget. Existing session item identities, order,
and stored scores stay unchanged when problem membership or dates change.

Migrations default old problems outside focus and old sessions to Entire
library. Exports and backups preserve membership; older backups receive safe
defaults for the new membership/source/explanation fields.

Validation: 75 backend and 31 web tests; Ruff/Pyright, ESLint/TypeScript, and
production build pass. Both migrations' PostgreSQL upgrade/backfill/defaults/
constraints, downgrade, and re-upgrade passed with disposable fictional data.
Independent review approved; QA passed. No live-browser end-to-end session ran.

Specs: [requirements](requirements.md), [approved design](design.md),
[plan](plan.md), [slice 01 verification](verification.md), and
[slice 02 verification](verification-slice-02.md).

Two implementation slices retain one commit each on `feature/interview-focus`.
The human pushed slice 01 and authorized slice 02. No PR exists as of the resume
check; slice 02 publication remains for the human to authorize or perform.
Merge remains manual.
