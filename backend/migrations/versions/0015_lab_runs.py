"""Failure lab runs: one row per finished (or abandoned) incident drill.

- lab_runs: whether the learner resolved the incident, how long it took in simulated seconds from the
  page, the actions they pressed (JSON list of {id, at, ok}), whether their diagnosis was right first
  time and how many hints they opened.

Revision ID: 0015_lab_runs
Revises: 0014_user_highlights
Create Date: 2026-12-14
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0015_lab_runs"
down_revision = "0014_user_highlights"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "lab_runs",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("user_id", sa.Text, nullable=False),
        sa.Column("drill_id", sa.Text, nullable=False),
        sa.Column("resolved", sa.Integer, nullable=False),
        sa.Column("sim_sec", sa.Integer, nullable=False),
        sa.Column("actions", sa.Text, nullable=False, server_default="[]"),
        sa.Column("diagnosis_correct", sa.Integer, nullable=False, server_default="0"),
        sa.Column("diagnosis_tries", sa.Integer, nullable=False, server_default="0"),
        sa.Column("hints_used", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_at", sa.Text, nullable=False),
    )
    op.create_index("ix_lab_runs_user_drill", "lab_runs", ["user_id", "drill_id"])


def downgrade() -> None:
    op.drop_index("ix_lab_runs_user_drill", table_name="lab_runs")
    op.drop_table("lab_runs")
