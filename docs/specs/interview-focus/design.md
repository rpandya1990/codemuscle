# Interview focus — design

Status: approved by the human ("looks good"). Requirements were explicitly approved
by the human ("Looks good"). Architect prepared this design read-only; Root
reviewed it and resolved pagination and empty-reason persistence details.

## 1. Problem statement

Maintain a durable shortlist within a large problem library and generate
sessions exclusively from its due problems. Extend the existing PostgreSQL,
SQLAlchemy, FastAPI, and Next.js application. Preserve attempts, schedules,
current scoring, Entire library sessions, and the existing topic dropdown.
No additional infrastructure or recommendation algorithm is needed.

## 2. Functional specs

Source: approved [requirements.md](requirements.md). No requirements changes
are proposed.

- **IF-01–IF-04:** Persistent membership; combined library filters and matching
  count; page-scoped bulk actions; existing priority editable from 1–5.
- **IF-05–IF-07:** Entire library remains the default. Focus sessions use only
  active, shortlisted problems due today or earlier, intersected with session
  filters. Existing selection ranks these candidates and never adds filler.
- **IF-08:** Distinguish empty focus, caught up, filters excluding due problems,
  and insufficient time.
- **IF-09:** Focus additions and replacements enforce current eligibility.
- **IF-10:** Membership/priority changes retain progress and existing queue
  items. There is no Practice any mode.

## 3. Design choices

### Shortlist storage

What we are evaluating: storing one persistent list independently of priority.
Simple combined filtering and preserving existing records matter most.

| Option | Advantages | Drawbacks |
| --- | --- | --- |
| Boolean on Problem — recommended | Simple migration, filtering, and edits | Multiple lists would require a later migration |
| List and membership tables | Supports named lists naturally | Extra entities and joins without a current requirement |

Use `interview_focus`. Revisit membership tables if named lists become required.

### Bulk mutations

What we are evaluating: predictable success/failure for current-page selections.
Avoiding partial application matters more than reusing an individual endpoint.

| Option | Advantages | Drawbacks |
| --- | --- | --- |
| One atomic endpoint — recommended | One request, all-or-nothing persistence | Adds a small endpoint |
| Individual PATCH requests | Reuses existing endpoint | Partial success and complicated recovery |

### Queue eligibility

What we are evaluating: consistent focus rules across generation, manual add,
and replacement while preserving Entire library behavior.

| Option | Advantages | Drawbacks |
| --- | --- | --- |
| Shared focus eligibility component — recommended | One predicate and explanation vocabulary | Small extraction from QueueService |
| Independent checks per operation | Less initial extraction | Rules can drift and allow bypasses |

Keep current scoring and diversity selection after candidate filtering.

### Complete library pagination

What we are evaluating: an accurate count and reachable matching pages under
IF-02. The current browser loads at most 5,000 problems before local pagination.

| Option | Advantages | Drawbacks |
| --- | --- | --- |
| Complete-list helper — recommended | Preserves current browser paging and selection behavior | Loads all matches; multiple requests for large libraries |
| Server-driven browser pagination | Bounded response sizes and browser memory | Broader change to existing paging, loading, and selection coordination |

Use a library-specific complete-list helper now. Prefer server-driven pagination
if observed library sizes make complete loading too expensive. No workload size
beyond the user's large library is assumed.

## 4. Software architecture and API

### Persistence and compatibility

Add an Alembic migration for:

- `problems.interview_focus`: nonnullable Boolean, database/application default
  false; existing rows backfill false.
- `queue_sessions.source`: nonnullable string constrained to `ENTIRE_LIBRARY`
  or `INTERVIEW_FOCUS`; default/backfill `ENTIRE_LIBRARY`.
- `queue_sessions.generation_empty_reason`: nullable string constrained to
  `EMPTY_FOCUS`, `NO_DUE_FOCUS`, `FILTERED_OUT`, or `INSUFFICIENT_TIME`.

Persist an initially empty session's explanation across GET and backup/restore.
Clear it in the same transaction as the first successful manual addition that
creates an item. An idempotent addition does not change it. A subsequently
emptied session therefore uses a generic message rather than a stale generation
explanation. Display the reason only when no visible items remain.

Preserving sessions means preserving item identities/order/status, scores, and
stored recommendation reasons. Existing related problem details remain live;
the feature does not introduce immutable copies of entire problems.

Generic database snapshots automatically include the new columns. Restore must
explicitly default absent new fields in older snapshots: false membership,
Entire library source, and null empty reason. The existing restore code supplies
null for absent columns, so database defaults alone are insufficient. Do not
broadly replace missing values for unrelated fields. Keep existing manifest
compatibility. Include focus membership in existing user-facing export formats.
Old imports without membership continue creating nonfocus problems; full
state preservation is provided by backup/restore, without new import round-trip
promises or changes to duplicate handling.

### Responsibilities and data flow

```text
Library / session planner → existing TypeScript clients → FastAPI routes
                                                       ↓
                         ProblemService / QueueService + focus eligibility
                                                       ↓
                          existing models, session, and scoring policy
```

Routes validate transport data and call services. ProblemService owns individual
and atomic bulk updates, filters, and transaction boundaries. QueueService uses
a shared focus eligibility component for query predicates and reason-producing
single-problem checks, then existing pure ranking/selection policy. Resolve
today once per operation and pass it into eligibility; retain current date
semantics. Concrete extraction/file organization belongs to SDE within current
feature packages. No broad service/DAO restructuring is required.

### Problem contracts

Create/update/response schemas include `interview_focus`. Create defaults false;
PATCH omission preserves the stored value. Explicit null is invalid for the new
nonnullable membership field. Existing priority bounds stay 1–5.

```http
PATCH /api/v1/problems/{id}
Content-Type: application/json

{"interview_focus": true, "priority": 5}
```

Return HTTP 200 with the existing Problem response plus membership. Do not
overwrite unrelated problem fields, attempts, or schedules.

```http
GET /api/v1/problems?interview_focus=true&topic_id=...&page=1&page_size=25
```

Membership is an optional Boolean filter: omission means unrestricted; true or
false filters exactly. Matching rows and `total` use the same combined
predicates, including existing archive-filter semantics and ordering.

```http
POST /api/v1/problems/interview-focus/bulk
Content-Type: application/json

{"problem_ids": ["uuid-a", "uuid-b"], "interview_focus": true}
```

Register the static route before conflicting dynamic routes. Accept a nonempty
UUID list limited to 25 entries, matching current browser page size; deduplicate
IDs. Validate every unique ID exists before changing any. Commit once.
Setting an already-present value is an idempotent success. Response HTTP 200:

```json
{"updated_count": 2, "problem_ids": ["uuid-a", "uuid-b"], "interview_focus": true}
```

Count means unique matched problems, including no-op updates. Missing IDs return
404 with no changes; invalid input returns 422.

### Library behavior

Add card membership toggles, edit membership and priority controls, a focus-only
filter, selection checkboxes, and explicitly named Select all on this page and
Add/Remove focus actions. Display selected count. Clear selection when any
filter or page changes. Disable conflicting mutations while pending. Preserve
the topic dropdown.

Add `fetchAllProblems` for the library, leaving existing `fetchProblems`
semantics intact for other callers. Request successive server pages with fixed
page size and identical filters, accumulating unique IDs until matching total
is fulfilled. Advance page on every request. Abort with an incomplete-load
error if a nonfinal page is unexpectedly short, a page is empty before the
expected total, a page adds no new IDs, or reported total changes between
responses. Never present a partial list as complete. Retain previous displayed
data on failure and provide retry; do not expose stale data as current results
for newly selected filters or allow selection against a failed filter load.

After a complete load, existing browser pagination/count use the accumulated
result. After mutations, reload matching data and clamp the page as needed.
Retain selection on a failed mutation. A confirmed save followed by refresh
failure says Saved, but the library could not refresh, rather than implying
the mutation failed. Distinguish this state from an unsuccessful save.

Complete loading does not promise database snapshot isolation across requests.
Concurrent edits can change membership/order without changing total. Unique-ID
and termination guards prevent duplicates or endless paging; detected
inconsistency is recoverable by refresh.

### Queue contracts and selection

Generation request gains optional `source`, default Entire library:

```json
{
  "source": "INTERVIEW_FOCUS",
  "available_minutes": 60,
  "topic_focus_ids": [],
  "difficulty_focus": [],
  "requested_problem_count": 5
}
```

Responses add `source` and nullable `generation_empty_reason`. Generation
continues returning 201, including valid empty sessions. Historical source
defaults to Entire library. No Practice any control or contract is added.

For focus sessions, candidates satisfy all of:

1. Membership true and unarchived.
2. Nonnull next revision date today or earlier.
3. Matching the session's topic and difficulty filters.

Use common predicates for generation and replacement and equivalent
reason-producing checks for additions. Existing score, diversity, duration,
available-time, and requested-count rules choose within this set. Do not fill
from outside it.

Empty-reason precedence:

| Condition | Persisted reason | User explanation |
| --- | --- | --- |
| No active shortlisted problems | `EMPTY_FOCUS` | Add problems to Interview focus |
| Active shortlist, none due | `NO_DUE_FOCUS` | You're caught up; no focus problems are due |
| Due focus problems, none match session filters | `FILTERED_OUT` | Adjust topic or difficulty filters |
| Matching problems, none fit available time | `INSUFFICIENT_TIME` | Increase available minutes |

Entire library selection and empty behavior remain unchanged.

Manual add retains its endpoint. An already-present item is an idempotent no-op,
even if its eligibility changed after generation. Otherwise ineligible focus
additions return 409 `FOCUS_PROBLEM_INELIGIBLE` with an explanation. Existing
items are not removed when membership or due date changes.

Focus replacement excludes already-used problem IDs and enforces the same
current eligibility. It must fit remaining session minutes using current queue
total accounting, excluding the replaced item. No eligible fitting replacement
returns 409 `NO_ELIGIBLE_REPLACEMENT` without changing the original item.
Entire library replacement behavior stays unchanged. Manual additions retain
existing capacity semantics: this feature adds eligibility restrictions, not a
new manual-add time-budget rule.

The queue client shows source and renders empty reasons from the returned
session, not unsaved planner controls. Read existing domain error messages:

```json
{"error":{"code":"FOCUS_PROBLEM_INELIGIBLE","message":"This problem is not due for revision.","details":{}}}
```

Extract `error.message` for actionable UI errors, with the existing generic HTTP
fallback when the body cannot be read or does not match the error shape.

### Transactions, concurrency, and security

Single/bulk updates change only requested fields. Bulk changes are one
transaction with rollback on failure. Concurrent membership edits retain
existing last-committed-write behavior; no optimistic versioning is introduced.
Eligibility reflects state read during each operation. A concurrent removal
after selection does not retroactively invalidate a saved session; stronger
cross-request serialization is not promised.

Use existing validation, session lifecycle, and access model. Add no outbound
integration or authentication changes. Expected errors expose reason codes and
safe messages, not database details. Existing application logging/error handling
is sufficient; no observability service is needed.

### Required verification

Cover membership defaults/persistence; atomic bulk success/no-op/failure;
combined filtering/count beyond one server page; migration and old snapshot
defaults; current backup round-trip; priority/history preservation; due/future/
null/archive eligibility; empty-reason precedence and clearing; source
persistence; manual-add/replacement bypass prevention and replacement capacity;
unchanged Entire library behavior. Web tests exercise page selection/reset,
failed mutations/refreshes, priority and membership controls, topic dropdown
preservation, source selection, and distinct empty explanations. Include
PostgreSQL migration verification alongside appropriate existing unit/API/web
checks. Missing environment-dependent verification must be reported explicitly.

## 5. Failure scenarios

| Trigger | Observable result | Stored effects and recovery |
| --- | --- | --- |
| Invalid priority, source, UUID, membership, or bulk size | HTTP 422 | No write; correct input |
| Missing problem in bulk request | HTTP 404 | Entire mutation unchanged |
| Persistence failure during bulk/generation | Existing server-error response | Rollback; membership retry is idempotent; generation retries may create another session if prior commit succeeded |
| Confirmed save followed by refresh failure | Saved-but-refresh-failed message | Saved state remains; refresh without implying rollback |
| Ineligible focus addition | HTTP 409 with reason | Session unchanged |
| No eligible fitting replacement | HTTP 409 with reason | Original item unchanged |
| No qualifying generation candidates | HTTP 201 and empty reason | Empty session persisted; adjust list, filters, or time |
| Membership changes after generation | Existing items remain | Future generation/add/replace uses current state |
| Old snapshot lacks new fields | Explicit compatibility defaults | Restore retains prior records and defaults new state |
| Incomplete/inconsistent multi-page load | Clear load error and retry | Do not present partial results as complete |
| Migration not applied | Existing startup/deployment failure path | Apply migrations before restarting app |

No unresolved decision blocks this design. Human design approval was received;
implementation planning and scoped code changes may proceed.
