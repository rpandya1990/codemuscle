import uuid
from datetime import date, timedelta
from typing import cast

from sqlalchemy import Select, select
from sqlalchemy.orm import Session, selectinload

from codemuscle.application.problems.schemas import ProblemResponse
from codemuscle.application.queues.eligibility import focus_ineligibility
from codemuscle.application.queues.policy import score_problem, select_candidates
from codemuscle.application.queues.schemas import (
    EmptyReason,
    QueueAddItemRequest,
    QueueGenerationRequest,
    QueueItemResponse,
    QueueItemUpdateRequest,
    QueueResponse,
    QueueSource,
)
from codemuscle.domain.enums import Difficulty
from codemuscle.domain.exceptions import (
    FocusProblemIneligibleError,
    NoEligibleReplacementError,
    ProblemNotFoundError,
    QueueNotFoundError,
)
from codemuscle.infrastructure.database.models import Problem, QueueItem, QueueSession


class QueueService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def generate(self, request: QueueGenerationRequest) -> QueueResponse:
        today = date.today()
        query = self._problem_query().where(Problem.archived_at.is_(None))
        if request.source == "INTERVIEW_FOCUS":
            query = query.where(Problem.interview_focus.is_(True))
        active = list(self.session.scalars(query).unique())
        topics = [str(topic) for topic in request.topic_focus_ids]
        difficulties = [difficulty.value for difficulty in request.difficulty_focus]
        due = [
            p for p in active if p.next_revision_date is not None and p.next_revision_date <= today
        ]
        if request.source == "INTERVIEW_FOCUS":
            problems = [
                p for p in active if focus_ineligibility(p, today, topics, difficulties) is None
            ]
        else:
            problems = [
                p
                for p in active
                if (not topics or any(str(t.id) in topics for t in p.topics))
                and (not difficulties or p.difficulty.value in difficulties)
            ]
        candidates = [score_problem(problem, today) for problem in problems]
        selected = select_candidates(
            candidates, request.available_minutes, request.requested_problem_count
        )
        empty_reason: EmptyReason | None = None
        if request.source == "INTERVIEW_FOCUS" and not selected:
            empty_reason = (
                "EMPTY_FOCUS"
                if not active
                else "NO_DUE_FOCUS"
                if not due
                else "FILTERED_OUT"
                if not problems
                else "INSUFFICIENT_TIME"
            )
        queue = QueueSession(
            source=request.source,
            generation_empty_reason=empty_reason,
            available_minutes=request.available_minutes,
            topic_focus_ids=[str(topic_id) for topic_id in request.topic_focus_ids],
            difficulty_focus=[difficulty.value for difficulty in request.difficulty_focus],
            requested_problem_count=request.requested_problem_count,
        )
        self.session.add(queue)
        for position, candidate in enumerate(selected, start=1):
            queue.items.append(
                QueueItem(
                    problem_id=candidate.problem.id,
                    position=position,
                    estimated_duration_minutes=candidate.duration,
                    recommendation_score=candidate.score,
                    recommendation_reasons=candidate.reasons,
                )
            )
        self.session.commit()
        return self.get(queue.id)

    def get(self, queue_id: uuid.UUID) -> QueueResponse:
        queue = self._get(queue_id)
        active_items = [item for item in queue.items if item.status != "REMOVED"]
        return QueueResponse(
            id=queue.id,
            source=cast(QueueSource, queue.source),
            generation_empty_reason=cast(EmptyReason | None, queue.generation_empty_reason),
            available_minutes=queue.available_minutes,
            topic_focus_ids=queue.topic_focus_ids,
            difficulty_focus=[Difficulty(value) for value in queue.difficulty_focus],
            requested_problem_count=queue.requested_problem_count,
            status=queue.status,
            created_at=queue.created_at,
            total_estimated_minutes=sum(
                item.estimated_duration_minutes
                for item in active_items
                if item.status != "POSTPONED"
            ),
            items=[self._item_response(item) for item in active_items],
        )

    def update_item(
        self, queue_id: uuid.UUID, item_id: uuid.UUID, request: QueueItemUpdateRequest
    ) -> QueueResponse:
        queue, item = self._get_item(queue_id, item_id)
        item.status = request.status
        if request.status == "POSTPONED":
            item.problem.next_revision_date = date.today() + timedelta(days=1)
            item.problem.next_revision_overridden = True
        self.session.commit()
        return self.get(queue.id)

    def remove_item(self, queue_id: uuid.UUID, item_id: uuid.UUID) -> QueueResponse:
        queue, item = self._get_item(queue_id, item_id)
        item.status = "REMOVED"
        self.session.commit()
        return self.get(queue.id)

    def add_item(self, queue_id: uuid.UUID, request: QueueAddItemRequest) -> QueueResponse:
        today = date.today()
        queue = self._get(queue_id)
        problem = self.session.get(Problem, request.problem_id)
        if problem is None:
            raise ProblemNotFoundError(request.problem_id)
        existing = next(
            (
                item
                for item in queue.items
                if item.problem_id == problem.id and item.status != "REMOVED"
            ),
            None,
        )
        if existing is None:
            if queue.source == "INTERVIEW_FOCUS":
                reason = focus_ineligibility(
                    problem, today, queue.topic_focus_ids, queue.difficulty_focus
                )
                if reason:
                    raise FocusProblemIneligibleError(reason)
            queue.generation_empty_reason = None
            candidate = score_problem(problem, today)
            queue.items.append(
                QueueItem(
                    problem_id=problem.id,
                    position=max((item.position for item in queue.items), default=0) + 1,
                    estimated_duration_minutes=candidate.duration,
                    recommendation_score=candidate.score,
                    recommendation_reasons=["Manually added to queue"],
                )
            )
            self.session.commit()
        return self.get(queue.id)

    def replace_item(self, queue_id: uuid.UUID, item_id: uuid.UUID) -> QueueResponse:
        queue, item = self._get_item(queue_id, item_id)
        today = date.today()
        excluded = {queue_item.problem_id for queue_item in queue.items}
        query = self._problem_query().where(
            Problem.archived_at.is_(None), Problem.id.not_in(excluded)
        )
        if queue.difficulty_focus:
            query = query.where(Problem.difficulty.in_(queue.difficulty_focus))
        problems = list(self.session.scalars(query).unique())
        if queue.source == "INTERVIEW_FOCUS":
            problems = [
                p
                for p in problems
                if focus_ineligibility(p, today, queue.topic_focus_ids, queue.difficulty_focus)
                is None
            ]
        candidates = sorted(
            (score_problem(problem, today) for problem in problems),
            key=lambda candidate: (-candidate.score, candidate.problem.title),
        )
        if queue.source == "INTERVIEW_FOCUS":
            remaining = queue.available_minutes - sum(
                i.estimated_duration_minutes
                for i in queue.items
                if i.id != item.id and i.status not in {"REMOVED", "POSTPONED"}
            )
            candidates = [candidate for candidate in candidates if candidate.duration <= remaining]
            if not candidates:
                raise NoEligibleReplacementError("No eligible replacement fits this focus session.")
        if candidates:
            replacement = candidates[0]
            item.problem_id = replacement.problem.id
            item.estimated_duration_minutes = replacement.duration
            item.recommendation_score = replacement.score
            item.recommendation_reasons = ["Replacement recommendation", *replacement.reasons]
            item.status = "PENDING"
            self.session.commit()
        return self.get(queue.id)

    def _get(self, queue_id: uuid.UUID) -> QueueSession:
        queue = self.session.scalar(
            select(QueueSession)
            .where(QueueSession.id == queue_id)
            .options(
                selectinload(QueueSession.items)
                .selectinload(QueueItem.problem)
                .selectinload(Problem.topics),
            )
        )
        if queue is None:
            raise QueueNotFoundError(queue_id)
        return queue

    def _get_item(self, queue_id: uuid.UUID, item_id: uuid.UUID) -> tuple[QueueSession, QueueItem]:
        queue = self._get(queue_id)
        item = next((candidate for candidate in queue.items if candidate.id == item_id), None)
        if item is None:
            raise QueueNotFoundError(queue_id)
        return queue, item

    @staticmethod
    def _item_response(item: QueueItem) -> QueueItemResponse:
        return QueueItemResponse(
            id=item.id,
            position=item.position,
            estimated_duration_minutes=item.estimated_duration_minutes,
            recommendation_score=item.recommendation_score,
            recommendation_reasons=item.recommendation_reasons,
            status=item.status,
            problem=ProblemResponse.model_validate(item.problem),
        )

    @staticmethod
    def _problem_query() -> Select[tuple[Problem]]:
        return select(Problem).options(
            selectinload(Problem.topics),
            selectinload(Problem.attempts),
        )
