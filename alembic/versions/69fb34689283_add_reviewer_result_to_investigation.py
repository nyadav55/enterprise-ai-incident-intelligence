"""add reviewer result to investigation

Revision ID: 69fb34689283
Revises: e866a6b2288b
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "69fb34689283"
down_revision: Union[str, Sequence[str], None] = "e866a6b2288b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "investigation_results",
        sa.Column("review", postgresql.JSONB(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("investigation_results", "review")