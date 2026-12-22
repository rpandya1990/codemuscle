from collections.abc import Sequence
from datetime import date

from codemuscle.infrastructure.database.models import Problem


def focus_ineligibility(
    problem: Problem, today: date, topics: Sequence[str], difficulties: Sequence[str]
) -> str | None:
    if not problem.interview_focus:
        return "This problem is not in Interview focus."
    if problem.archived_at is not None:
        return "This problem is archived."
    if problem.next_revision_date is None or problem.next_revision_date > today:
        return "This problem is not due for revision."
    if topics and not any(str(topic.id) in topics for topic in problem.topics):
        return "This problem does not match the session topics."
    if difficulties and problem.difficulty.value not in difficulties:
        return "This problem does not match the session difficulties."
    return None
