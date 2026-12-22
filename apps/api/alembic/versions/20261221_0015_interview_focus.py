"""Add persistent Interview focus membership."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261221_0015"
down_revision: str | None = "20260912_0014"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "problems",
        sa.Column("interview_focus", sa.Boolean(), server_default=sa.false(), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("problems", "interview_focus")
