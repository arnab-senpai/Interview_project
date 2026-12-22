"""Timed checks, and written answers in mocks.

- prep_mocks.answers: JSON, round id -> {text or parts, seconds}, saved while the learner writes
- prep_checks: one row per run of a baseline or checkpoint, with its picked problems, answers and results

Revision ID: 0020_timed_checks
Revises: 0019_build_steps
Create Date: 2026-12-22
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0020_timed_checks"
down_revision = "0019_build_steps"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("prep_mocks", sa.Column("answers", sa.Text, nullable=True))
    op.create_table(
        "prep_checks",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("user_id", sa.Text, nullable=False),
        sa.Column("check_id", sa.Text, nullable=False),
        sa.Column("picks", sa.Text, nullable=False),  # JSON: item id -> LeetCode slug
        sa.Column("answers", sa.Text, nullable=False, server_default="{}"),  # JSON: item id -> {text or parts, seconds}
        sa.Column("results", sa.Text, nullable=True),  # JSON: item id -> result, set when the check is finished
        sa.Column("seconds", sa.Integer, nullable=True),
        sa.Column("started_on", sa.Text, nullable=False),
        sa.Column("started_at", sa.Text, nullable=False),
        sa.Column("finished_at", sa.Text, nullable=True),
        sa.Column("updated_at", sa.Text, nullable=False),
    )
    op.create_index("idx_prep_checks_user", "prep_checks", ["user_id", "check_id"])


def downgrade() -> None:
    op.drop_index("idx_prep_checks_user", table_name="prep_checks")
    op.drop_table("prep_checks")
    with op.batch_alter_table("prep_mocks") as batch:
        batch.drop_column("answers")
