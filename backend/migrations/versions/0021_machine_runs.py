"""Machine coding runs: one row per 90-minute build, with its code, test results and review answers.

Revision ID: 0021_machine_runs
Revises: 0020_timed_checks
Create Date: 2026-12-22
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0021_machine_runs"
down_revision = "0020_timed_checks"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "prep_machine_runs",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("user_id", sa.Text, nullable=False),
        sa.Column("build_id", sa.Text, nullable=False),
        sa.Column("code", sa.Text, nullable=False, server_default=""),
        sa.Column("answers", sa.Text, nullable=False, server_default="{}"),  # JSON: review question id -> text
        sa.Column("results", sa.Text, nullable=False, server_default="{}"),  # JSON: stage -> {passed, total}, mustSeconds
        sa.Column("seconds", sa.Integer, nullable=True),
        sa.Column("started_on", sa.Text, nullable=False),
        sa.Column("started_at", sa.Text, nullable=False),
        sa.Column("finished_at", sa.Text, nullable=True),
        sa.Column("updated_at", sa.Text, nullable=False),
    )
    op.create_index("idx_prep_machine_runs_user", "prep_machine_runs", ["user_id", "build_id"])


def downgrade() -> None:
    op.drop_index("idx_prep_machine_runs_user", table_name="prep_machine_runs")
    op.drop_table("prep_machine_runs")
