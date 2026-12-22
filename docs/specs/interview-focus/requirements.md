# Interview focus — functional requirements

Status: approved by the human ("Looks good"), including the proposed defaults.

## Problem and outcome

A large library spreads revision time across problems with unequal interview value.
Maintain one personal Interview focus shortlist and generate sessions exclusively
from shortlisted problems due for revision. Focus membership is independent of
topic, difficulty, and priority. There is no Practice any mode.

## Acceptance criteria

- **IF-01 — Membership:** Each problem has an Interview focus toggle on its
  library card and edit dialog. Changes persist across reloads. Existing problems
  initially remain outside focus.
- **IF-02 — Library view:** An Interview focus only filter combines with search,
  topic, difficulty, and archived filters. Display the matching problem count
  across pagination.
- **IF-03 — Bulk curation:** Select individual problems or all problems on the
  current page, then explicitly add or remove selected problems from focus.
  Selection clears when filters or pages change. Failed actions report failure
  and must not appear successful.
- **IF-04 — Priority:** The edit dialog exposes existing priority from 1–5,
  with 5 highest. Priority does not determine focus membership.
- **IF-05 — Session source:** Session planning offers Entire library and
  Interview focus. Entire library remains the default and preserves existing
  behavior. No Practice any mode is added.
- **IF-06 — Due-only eligibility:** Focus candidates must be shortlisted,
  unarchived, and have a revision date today or earlier. Session topic and
  difficulty filters further narrow candidates. Future-dated and undated
  problems are excluded.
- **IF-07 — Selection:** Existing priority, mastery, revision history, time
  budget, and requested count govern selection within eligible candidates.
  Shortages produce shorter queues; never add filler outside the eligible set.
- **IF-08 — Empty results:** If a nonempty active shortlist has no due problems,
  show “You're caught up” and explain that no focus problems are due. Distinguish
  an empty active shortlist, filters excluding due problems, and insufficient
  time to fit a problem, with appropriate explanations.
- **IF-09 — Queue consistency:** Manual additions and replacements in focus
  sessions satisfy the same current membership, due-date, archive, and session
  filter rules. Invalid additions explain the reason. If no valid replacement
  exists, retain the original item and explain why.
- **IF-10 — Progress preservation:** Membership and priority changes do not
  reset attempts, mastery, or revision dates. Removing from focus does not delete
  or archive the problem. Already-generated queues retain their items; changes
  affect future generation and future additions or replacements.

## Examples

- Focus A due yesterday, focus B due tomorrow, and nonfocus C overdue: only A
  qualifies for a focus session.
- Focus A has no revision date: it remains in the shortlist but does not enter
  a due-only session. It can be practiced manually from the library or assigned
  a revision date through the existing edit dialog.
- One eligible problem fits a requested five-problem session: return one.
- Removing A from focus preserves its attempt history and already-generated
  queue items.

## Approved defaults

1. Undated/new problems are not due. This follows the due-only scope.
2. Select all means the current page; there is no implicit cross-page selection.
3. Previously generated session contents are preserved.
4. Manual additions and replacements cannot bypass focus eligibility.
5. Due dates use the application's existing definition of today; timezone
   configuration is not part of this change.

## Out of scope

Multiple named lists, automatic recommendations, company profiles, interview
deadlines, a new scoring or scheduling algorithm, Practice any, and resetting
historical data. Existing topic dropdown changes are preserved.

## Approval checkpoint

The human approved these saved requirements and defaults. Architectural design
is the next stage and requires separate human approval before implementation.
