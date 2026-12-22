"""Persist queue source and empty generation explanation."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261221_0016"
down_revision: str | None = "20261221_0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "queue_sessions",
        sa.Column("source", sa.String(30), server_default="ENTIRE_LIBRARY", nullable=False),
    )
    op.add_column("queue_sessions", sa.Column("generation_empty_reason", sa.String(30)))
    op.create_check_constraint(
        "queue_source", "queue_sessions", "source IN ('ENTIRE_LIBRARY', 'INTERVIEW_FOCUS')"
    )
    op.create_check_constraint(
        "queue_empty_reason",
        "queue_sessions",
        "generation_empty_reason IN ('EMPTY_FOCUS', 'NO_DUE_FOCUS', "
            "'FILTERED_OUT', 'INSUFFICIENT_TIME')",
    )


def downgrade() -> None:
    op.drop_constraint("queue_empty_reason", "queue_sessions", type_="check")
    op.drop_constraint("queue_source", "queue_sessions", type_="check")
    op.drop_column("queue_sessions", "generation_empty_reason")
    op.drop_column("queue_sessions", "source")
