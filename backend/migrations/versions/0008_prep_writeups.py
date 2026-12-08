"""Timed HLD design write-ups for the 12-week plan.

- prep_writeups: one timed attempt at a design from content/prep/designs. The learner writes six
  parts against the clock, then sees the reference answer and ticks the 12-point rubric. The
  score sets the confidence on the plan task that points to the design.

Revision ID: 0008_prep_writeups
Revises: 0007_prep
Create Date: 2026-12-08
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0008_prep_writeups"
down_revision = "0007_prep"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "prep_writeups",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("user_id", sa.Text, nullable=False),
        sa.Column("design_id", sa.Text, nullable=False),
        sa.Column("written_on", sa.Text, nullable=False),  # the learner's local date
        sa.Column("seconds", sa.Integer, nullable=False),  # time on the clock when submitted
        sa.Column("answers", sa.Text, nullable=False),  # JSON: part id -> text
        sa.Column("ticks", sa.Text, nullable=True),  # JSON list of rubric ids, null until self-graded
        sa.Column("score", sa.Integer, nullable=True),  # 0-12, null until self-graded
        sa.Column("created_at", sa.Text, nullable=False),
        sa.Column("updated_at", sa.Text, nullable=False),
    )
    op.create_index("idx_prep_writeups_user", "prep_writeups", ["user_id", "design_id"])


def downgrade() -> None:
    op.drop_index("idx_prep_writeups_user", table_name="prep_writeups")
    op.drop_table("prep_writeups")
