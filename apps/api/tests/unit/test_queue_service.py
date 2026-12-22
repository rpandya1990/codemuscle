from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from codemuscle.application.problems.schemas import ProblemCreate
from codemuscle.application.problems.service import ProblemService
from codemuscle.application.queues.schemas import QueueGenerationRequest, QueueItemUpdateRequest
from codemuscle.application.queues.service import QueueService
from codemuscle.domain.enums import Difficulty
from codemuscle.infrastructure.database.base import Base
from codemuscle.infrastructure.database.models import Attempt, Problem, Topic  # noqa: F401


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as database_session:
        yield database_session


def test_generate_persist_and_edit_queue(session: Session) -> None:
    problems = ProblemService(session)
    problems.create(ProblemCreate(title="Two Sum", difficulty=Difficulty.EASY, topics=["Arrays"]))
    problems.create(
        ProblemCreate(title="Course Schedule", difficulty=Difficulty.MEDIUM, topics=["Graphs"])
    )
    problems.create(ProblemCreate(title="LRU Cache", difficulty=Difficulty.HARD))
    service = QueueService(session)

    queue = service.generate(QueueGenerationRequest(available_minutes=60))
    assert queue.total_estimated_minutes <= 60
    assert len(queue.items) == 2
    assert all(item.recommendation_reasons for item in queue.items)

    postponed = service.update_item(
        queue.id, queue.items[0].id, QueueItemUpdateRequest(status="POSTPONED")
    )
    assert postponed.items[0].status == "POSTPONED"
    replaced = service.replace_item(queue.id, queue.items[1].id)
    assert any(
        "Replacement recommendation" in item.recommendation_reasons for item in replaced.items
    )
    removed = service.remove_item(queue.id, queue.items[0].id)
    assert len(removed.items) == 1


def test_generate_filters_multiple_difficulties(session: Session) -> None:
    problems = ProblemService(session)
    problems.create(ProblemCreate(title="Easy", difficulty=Difficulty.EASY))
    problems.create(ProblemCreate(title="Medium", difficulty=Difficulty.MEDIUM))
    problems.create(ProblemCreate(title="Hard", difficulty=Difficulty.HARD))

    queue = QueueService(session).generate(
        QueueGenerationRequest(
            available_minutes=120,
            difficulty_focus=[Difficulty.EASY, Difficulty.HARD],
        )
    )

    assert queue.difficulty_focus == [Difficulty.EASY, Difficulty.HARD]
    assert {item.problem.difficulty for item in queue.items} == {
        Difficulty.EASY,
        Difficulty.HARD,
    }


def test_focus_empty_and_due_only(session: Session) -> None:
    from datetime import date

    service = QueueService(session)
    request = QueueGenerationRequest(available_minutes=60, source="INTERVIEW_FOCUS")
    assert service.generate(request).generation_empty_reason == "EMPTY_FOCUS"
    problems = ProblemService(session)
    problem = problems.create(ProblemCreate(title="Due", interview_focus=True))
    assert service.generate(request).generation_empty_reason == "NO_DUE_FOCUS"
    model = session.get(Problem, problem.id)
    assert model is not None
    model.next_revision_date = date.today()
    session.commit()
    queue = service.generate(request)
    assert [item.problem.id for item in queue.items] == [problem.id]
    assert queue.source == "INTERVIEW_FOCUS"


@pytest.mark.parametrize(
    "kind", ["nonfocus", "future", "undated", "archived", "topic", "difficulty"]
)
def test_focus_rejects_ineligible_additions(session: Session, kind: str) -> None:
    from datetime import date, timedelta

    from codemuscle.application.queues.schemas import QueueAddItemRequest
    from codemuscle.domain.exceptions import FocusProblemIneligibleError

    service = QueueService(session)
    seed = ProblemService(session).create(ProblemCreate(title="Seed", topics=["Arrays"]))
    request = QueueGenerationRequest(
        available_minutes=60,
        source="INTERVIEW_FOCUS",
        topic_focus_ids=[seed.topics[0].id],
        difficulty_focus=[Difficulty.EASY],
    )
    queue = service.generate(request)
    candidate = ProblemService(session).create(
        ProblemCreate(
            title="Candidate",
            interview_focus=kind != "nonfocus",
            difficulty=Difficulty.MEDIUM if kind == "difficulty" else Difficulty.EASY,
            topics=["Graphs" if kind == "topic" else "Arrays"],
        )
    )
    model = session.get(Problem, candidate.id)
    assert model is not None
    model.next_revision_date = (
        None if kind == "undated" else date.today() + timedelta(days=1 if kind == "future" else 0)
    )
    if kind == "archived":
        ProblemService(session).archive(candidate.id)
    session.commit()
    with pytest.raises(FocusProblemIneligibleError):
        service.add_item(queue.id, QueueAddItemRequest(problem_id=candidate.id))
    assert service.get(queue.id).items == []
    assert all(item.problem.id != candidate.id for item in service.generate(request).items)


def test_focus_empty_reasons_add_and_snapshot_preservation(session: Session) -> None:
    from datetime import date, timedelta

    from codemuscle.application.problems.schemas import ProblemUpdate
    from codemuscle.application.queues.schemas import QueueAddItemRequest

    service = QueueService(session)
    request = QueueGenerationRequest(available_minutes=5, source="INTERVIEW_FOCUS")
    p = ProblemService(session).create(
        ProblemCreate(
            title="A", interview_focus=True, difficulty=Difficulty.EASY, topics=["Arrays"]
        )
    )
    model = session.get(Problem, p.id)
    assert model is not None
    model.next_revision_date = date.today()
    session.commit()
    queue = service.generate(request)
    assert queue.generation_empty_reason == "INSUFFICIENT_TIME"
    filtered = service.generate(
        QueueGenerationRequest(
            available_minutes=60, source="INTERVIEW_FOCUS", difficulty_focus=[Difficulty.HARD]
        )
    )
    assert filtered.generation_empty_reason == "FILTERED_OUT"
    added = service.add_item(queue.id, QueueAddItemRequest(problem_id=p.id))
    assert added.generation_empty_reason is None
    original = added.items[0]
    ProblemService(session).update(p.id, ProblemUpdate(interview_focus=False, priority=5))
    model.next_revision_date = date.today() + timedelta(days=3)
    session.commit()
    unchanged = service.add_item(queue.id, QueueAddItemRequest(problem_id=p.id))
    assert len(unchanged.items) == 1
    assert unchanged.items[0].id == original.id
    assert unchanged.items[0].recommendation_score == original.recommendation_score
    assert service.get(queue.id).source == "INTERVIEW_FOCUS"
    assert service.remove_item(queue.id, original.id).generation_empty_reason is None
    legacy = service.generate(QueueGenerationRequest(available_minutes=60))
    assert legacy.source == "ENTIRE_LIBRARY"
    assert legacy.items


def test_focus_replacement_respects_capacity_and_keeps_original_on_failure(
    session: Session,
) -> None:
    from datetime import date

    from codemuscle.domain.exceptions import NoEligibleReplacementError

    problems = ProblemService(session)
    for title in ["A", "B"]:
        p = problems.create(
            ProblemCreate(title=title, interview_focus=True, estimated_duration_minutes=20)
        )
        model = session.get(Problem, p.id)
        assert model is not None
        model.next_revision_date = date.today()
    session.commit()
    service = QueueService(session)
    queue = service.generate(QueueGenerationRequest(available_minutes=40, source="INTERVIEW_FOCUS"))
    original = queue.items[0]
    replacement = problems.create(
        ProblemCreate(title="Replacement", interview_focus=True, estimated_duration_minutes=30)
    )
    model = session.get(Problem, replacement.id)
    assert model is not None
    model.next_revision_date = date.today()
    session.commit()
    with pytest.raises(NoEligibleReplacementError):
        service.replace_item(queue.id, original.id)
    assert service.get(queue.id).items[0].problem.id == original.problem.id
    service.update_item(queue.id, queue.items[1].id, QueueItemUpdateRequest(status="POSTPONED"))
    replaced = service.replace_item(queue.id, original.id)
    assert replaced.items[0].problem.id == replacement.id
    assert replaced.total_estimated_minutes == 30
