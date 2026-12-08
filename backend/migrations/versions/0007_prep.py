"""12-week prep plan: the plan, DSA solve log, re-solve schedule and task check-offs.

- prep_plans: one plan per learner (start date, hours a week, level, language).
- prep_attempts: every DSA problem attempt (first solve or re-solve) with time,
  result, mistake tag and a note. Problems are LeetCode slugs from content/prep/dsa.yaml.
- prep_resolves: when each attempted problem comes back, and whether it has retired.
- prep_tasks: LLD, HLD and practice tasks from content/prep/plan.yaml the learner ticked off.

Revision ID: 0007_prep
Revises: 0006_placement
Create Date: 2026-12-08
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0007_prep"
down_revision = "0006_placement"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "prep_plans",
        sa.Column("user_id", sa.Text, primary_key=True),
        sa.Column("plan_id", sa.Text, nullable=False),
        sa.Column("start_date", sa.Text, nullable=False),  # a Monday, ISO date
        sa.Column("hours_per_week", sa.Float, nullable=False),
        sa.Column("level", sa.Text, nullable=False),
        sa.Column("language", sa.Text, nullable=False),
        sa.Column("created_at", sa.Text, nullable=False),
        sa.Column("updated_at", sa.Text, nullable=False),
    )
    op.create_table(
        "prep_attempts",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("user_id", sa.Text, nullable=False),
        sa.Column("problem_id", sa.Text, nullable=False),
        sa.Column("kind", sa.Text, nullable=False),  # new | resolve
        sa.Column("attempted_on", sa.Text, nullable=False),  # the learner's local date
        sa.Column("minutes", sa.Integer, nullable=False),
        sa.Column("result", sa.Text, nullable=False),  # clean | hint | solution | failed
        sa.Column("mistake", sa.Text, nullable=True),
        sa.Column("note", sa.Text, nullable=True),
        sa.Column("created_at", sa.Text, nullable=False),
    )
    op.create_index("idx_prep_attempts_user", "prep_attempts", ["user_id", "attempted_on"])
    op.create_table(
        "prep_resolves",
        sa.Column("user_id", sa.Text, primary_key=True),
        sa.Column("problem_id", sa.Text, primary_key=True),
        sa.Column("due_on", sa.Text, nullable=True),  # null once retired
        sa.Column("clean_streak", sa.Integer, nullable=False, server_default="0"),
        sa.Column("retired", sa.Integer, nullable=False, server_default="0"),
        sa.Column("updated_at", sa.Text, nullable=False),
    )
    op.create_table(
        "prep_tasks",
        sa.Column("user_id", sa.Text, primary_key=True),
        sa.Column("task_id", sa.Text, primary_key=True),
        sa.Column("done_on", sa.Text, nullable=False),
        sa.Column("confidence", sa.Text, nullable=True),  # shaky | ok | solid
        sa.Column("note", sa.Text, nullable=True),
        sa.Column("updated_at", sa.Text, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("prep_tasks")
    op.drop_table("prep_resolves")
    op.drop_index("idx_prep_attempts_user", table_name="prep_attempts")
    op.drop_table("prep_attempts")
    op.drop_table("prep_plans")
