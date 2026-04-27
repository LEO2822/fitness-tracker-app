"""add coach message conversations

Revision ID: 002
Revises: 001
Create Date: 2026-04-27
"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel
from alembic import op

revision: str = "002"
down_revision: str | None = "001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "coachmessagerecord",
        sa.Column(
            "conversation_id",
            sqlmodel.sql.sqltypes.AutoString(),
            nullable=False,
            server_default="default",
        ),
    )
    op.create_index(
        op.f("ix_coachmessagerecord_conversation_id"),
        "coachmessagerecord",
        ["conversation_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_coachmessagerecord_conversation_id"),
        table_name="coachmessagerecord",
    )
    op.drop_column("coachmessagerecord", "conversation_id")
