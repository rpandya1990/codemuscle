import uuid
from collections.abc import Iterator
from datetime import date

import pytest
from pydantic import HttpUrl
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from codemuscle.application.problems.schemas import ProblemCreate, ProblemUpdate
from codemuscle.application.problems.service import ProblemService
from codemuscle.application.scheduling.schemas import ScheduleOverrideRequest
from codemuscle.domain.enums import Difficulty
from codemuscle.domain.exceptions import ProblemNotFoundError
from codemuscle.infrastructure.database.base import Base
from codemuscle.infrastructure.database.models import Attempt, Problem, Topic  # noqa: F401


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as database_session:
        yield database_session


def test_create_update_filter_archive_and_restore_problem(session: Session) -> None:
    service = ProblemService(session)
    created = service.create(
        ProblemCreate(
            title="Two Sum",
            url=HttpUrl("https://leetcode.com/problems/two-sum/"),
            difficulty=Difficulty.EASY,
            solution="def two_sum(nums, target):\n    return []",
            topics=["Array", "Hash Table", "array"],
        )
    )

    assert {topic.name for topic in created.topics} == {"Array", "Hash Table"}
    assert created.solution == "def two_sum(nums, target):\n    return []"
    assert service.list(search="two", difficulty=Difficulty.EASY).total == 1
    assert service.list(topic_id=created.topics[0].id).total == 1

    updated = service.update(
        created.id,
        ProblemUpdate(
            title="Two Sum Updated",
            priority=5,
            solution="def two_sum(nums, target):\n    return [0, 1]",
            topics=["Arrays"],
        ),
    )
    assert updated.title == "Two Sum Updated"
    assert updated.priority == 5
    assert updated.solution == "def two_sum(nums, target):\n    return [0, 1]"
    assert [topic.name for topic in updated.topics] == ["Arrays"]

    assert service.archive(created.id).archived_at is not None
    assert service.list().total == 0
    assert service.list(archived=True).total == 1
    assert service.restore(created.id).archived_at is None

    overridden = service.override_schedule(
        created.id, ScheduleOverrideRequest(next_revision_date=date(2026, 8, 15))
    )
    assert overridden.next_revision_date == date(2026, 8, 15)
    assert overridden.next_revision_overridden is True
    cleared = service.clear_schedule_override(created.id)
    assert cleared.next_revision_date == cleared.calculated_next_revision_date
    assert cleared.next_revision_overridden is False


def test_duplicate_detection_returns_strongest_reason(session: Session) -> None:
    service = ProblemService(session)
    service.create(
        ProblemCreate(
            title="Two Sum",
            url=HttpUrl("https://leetcode.com/problems/two-sum/"),
            platform="LeetCode",
            platform_identifier="1",
        )
    )

    duplicates = service.duplicates(
        title="two-sum",
        url="https://leetcode.com/problems/two-sum",
        platform="leetcode",
        platform_identifier="1",
    )

    assert len(duplicates) == 1
    assert duplicates[0].confidence == 1.0
    assert duplicates[0].reason == "Exact normalized URL match"

    fuzzy = service.duplicates(title="Two Sums", url=None, platform=None, platform_identifier=None)
    assert fuzzy[0].reason == "Similar normalized title"


def test_missing_problem_raises_domain_error(session: Session) -> None:
    with pytest.raises(ProblemNotFoundError):
        ProblemService(session).get(uuid.uuid4())


def test_focus_membership_and_atomic_bulk(session: Session) -> None:
    service = ProblemService(session)
    first = service.create(ProblemCreate(title="First"))
    second = service.create(ProblemCreate(title="Second"))
    assert first.interview_focus is False
    service.bulk_focus([first.id, second.id], True)
    assert service.list(interview_focus=True).total == 2
    with pytest.raises(ProblemNotFoundError):
        service.bulk_focus([first.id, uuid.uuid4()], False)
    assert service.get(first.id).interview_focus is True
    service.update(first.id, ProblemUpdate(priority=5, interview_focus=False))
    assert service.list(interview_focus=False).total == 1
    assert service.get(first.id).priority == 5


def test_focus_patch_omission_and_null_validation(session: Session) -> None:
    from pydantic import ValidationError

    service = ProblemService(session)
    problem = service.create(ProblemCreate(title="Persist", interview_focus=True))
    updated = service.update(problem.id, ProblemUpdate(title="Renamed"))
    assert updated.interview_focus is True
    assert updated.next_revision_date == problem.next_revision_date
    assert updated.total_attempts == problem.total_attempts
    with pytest.raises(ValidationError):
        ProblemUpdate.model_validate({"interview_focus": None})
    assert service.bulk_focus([problem.id, problem.id], True) == [problem.id]
    assert service.list(search="renamed", interview_focus=True).total == 1
