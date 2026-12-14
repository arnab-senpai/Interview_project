"""Engineer's shelf: which outside readings a learner has finished.

- shelf_reads: one row per (user, shelf entry) the learner marked as read. The entry is a guide id
  from content/prep/shelf; its highlights, notes and cards live in the existing tables.

Revision ID: 0015_shelf_reads
Revises: 0014_user_highlights
Create Date: 2026-12-14
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0015_shelf_reads"
down_revision = "0014_user_highlights"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "shelf_reads",
        sa.Column("user_id", sa.Text, nullable=False),
        sa.Column("guide_id", sa.Text, nullable=False),
        sa.Column("read_on", sa.Text, nullable=False),
        sa.PrimaryKeyConstraint("user_id", "guide_id"),
    )


def downgrade() -> None:
    op.drop_table("shelf_reads")
