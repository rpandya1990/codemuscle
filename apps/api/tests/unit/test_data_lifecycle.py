from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from codemuscle.application.attempts.schemas import AttemptCreate
from codemuscle.application.attempts.service import AttemptService
from codemuscle.application.data_lifecycle.schemas import (
    BackupCreateRequest,
    DeleteDataRequest,
    ExportRequest,
    RestoreRequest,
)
from codemuscle.application.data_lifecycle.service import DataLifecycleService
from codemuscle.application.problems.schemas import ProblemCreate
from codemuscle.application.problems.service import ProblemService
from codemuscle.config import Settings
from codemuscle.domain.enums import AttemptOutcome
from codemuscle.domain.exceptions import DataLifecycleError
from codemuscle.infrastructure.database.base import Base
from codemuscle.infrastructure.database.models import Problem


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as database_session:
        yield database_session


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    for name in ("imports", "exports", "backups"):
        (tmp_path / name).mkdir()
    return tmp_path


def service(session: Session, workspace: Path) -> DataLifecycleService:
    return DataLifecycleService(session, Settings(workspace_path=workspace))


@pytest.mark.parametrize(
    ("format_name", "suffix"), [("CSV", ".csv"), ("JSON", ".json"), ("XLSX", ".xlsx")]
)
def test_exports_create_private_artifacts(
    session: Session, workspace: Path, format_name: str, suffix: str
) -> None:
    ProblemService(session).create(
        ProblemCreate(title="Two Sum", topics=["Arrays"], interview_focus=True)
    )
    result = service(session, workspace).export(ExportRequest(format=format_name))
    assert result.problem_count == 1
    assert result.filename.endswith(suffix)
    assert (workspace / "exports" / result.filename).is_file()
    target = workspace / "exports" / result.filename
    if format_name == "JSON":
        import json

        assert json.loads(target.read_text())["problems"][0]["interview_focus"] is True
    elif format_name == "CSV":
        import csv

        with target.open() as handle:
            assert next(csv.DictReader(handle))["interview_focus"] == "True"
    else:
        from openpyxl import load_workbook

        workbook = load_workbook(target)
        rows = list(workbook["Problems"].values)
        assert rows[1][rows[0].index("Interview focus")] is True
        workbook.close()


def test_backup_restore_replaces_database_transactionally(
    session: Session, workspace: Path
) -> None:
    problems = ProblemService(session)
    preserved = problems.create(ProblemCreate(title="Preserved"))
    AttemptService(session).create(
        preserved.id, AttemptCreate(outcome=AttemptOutcome.SOLVED_INDEPENDENTLY)
    )
    lifecycle = service(session, workspace)
    backup = lifecycle.create_backup(BackupCreateRequest())
    problems.create(ProblemCreate(title="Created later"))

    restored = lifecycle.restore(backup.id, RestoreRequest(confirmation="RESTORE"))
    titles = set(session.scalars(select(Problem.title)))
    assert restored.status == "COMPLETED"
    assert titles == {"Preserved"}
    assert ProblemService(session).get(preserved.id).total_attempts == 1


def test_restore_and_delete_require_exact_confirmation(session: Session, workspace: Path) -> None:
    lifecycle = service(session, workspace)
    backup = lifecycle.create_backup(BackupCreateRequest())
    with pytest.raises(DataLifecycleError):
        lifecycle.restore(backup.id, RestoreRequest(confirmation="yes"))
    with pytest.raises(DataLifecycleError):
        lifecycle.delete_all(DeleteDataRequest(confirmation="yes"))


def test_delete_clears_selected_data_and_preserves_backups(
    session: Session, workspace: Path
) -> None:
    ProblemService(session).create(ProblemCreate(title="Delete me"))
    lifecycle = service(session, workspace)
    backup = lifecycle.create_backup(BackupCreateRequest())
    (workspace / "imports" / "private.csv").write_text("secret", encoding="utf-8")

    result = lifecycle.delete_all(
        DeleteDataRequest(confirmation="DELETE ALL DATA", delete_backup_files=False)
    )
    assert session.scalar(select(Problem)) is None
    assert list((workspace / "imports").iterdir()) == []
    assert (workspace / "backups" / backup.filename).is_file()
    assert result.backups_preserved is True


def test_focus_snapshot_legacy_default_and_round_trip(session: Session, workspace: Path) -> None:
    problems = ProblemService(session)
    created = problems.create(ProblemCreate(title="Focus backup", interview_focus=True))
    lifecycle = service(session, workspace)
    snapshot = lifecycle._snapshot()
    lifecycle._restore_snapshot(snapshot)
    session.commit()
    session.expire_all()
    assert problems.get(created.id).interview_focus is True
    for row in snapshot["problems"]:
        row.pop("interview_focus")
    lifecycle._restore_snapshot(snapshot)
    session.commit()
    session.expire_all()
    assert problems.get(created.id).interview_focus is False


def test_queue_source_snapshot_compatibility(session: Session, workspace: Path) -> None:
    from codemuscle.application.queues.schemas import QueueGenerationRequest
    from codemuscle.application.queues.service import QueueService

    queues = QueueService(session)
    queue = queues.generate(QueueGenerationRequest(available_minutes=60, source="INTERVIEW_FOCUS"))
    lifecycle = service(session, workspace)
    snapshot = lifecycle._snapshot()
    lifecycle._restore_snapshot(snapshot)
    session.commit()
    session.expire_all()
    restored = queues.get(queue.id)
    assert restored.source == "INTERVIEW_FOCUS"
    assert restored.generation_empty_reason == "EMPTY_FOCUS"
    for row in snapshot["queue_sessions"]:
        row.pop("source")
        row.pop("generation_empty_reason")
    lifecycle._restore_snapshot(snapshot)
    session.commit()
    session.expire_all()
    assert queues.get(queue.id).source == "ENTIRE_LIBRARY"
    assert queues.get(queue.id).generation_empty_reason is None
