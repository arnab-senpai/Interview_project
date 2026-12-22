"""Repair runs: one row per broken project a learner downloads and fixes.

Revision ID: 0022_repair_runs
Revises: 0021_machine_runs
Create Date: 2026-12-23
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0022_repair_runs"
down_revision = "0021_machine_runs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "prep_repair_runs",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("user_id", sa.Text, nullable=False),
        sa.Column("project_id", sa.Text, nullable=False),
        sa.Column("seconds", sa.Integer, nullable=True),  # set when the learner stops the clock
        sa.Column("result", sa.Text, nullable=True),  # JSON: fixed bug ids, brokeOther, note
        sa.Column("started_on", sa.Text, nullable=False),
        sa.Column("started_at", sa.Text, nullable=False),
        sa.Column("finished_at", sa.Text, nullable=True),
        sa.Column("updated_at", sa.Text, nullable=False),
    )
    op.create_index("idx_prep_repair_runs_user", "prep_repair_runs", ["user_id", "project_id"])


def downgrade() -> None:
    op.drop_index("idx_prep_repair_runs_user", table_name="prep_repair_runs")
    op.drop_table("prep_repair_runs")
