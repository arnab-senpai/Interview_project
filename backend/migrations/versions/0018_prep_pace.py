"""Falling behind without guilt: a weekly study-day goal, the check-in's dismissal, and plan changes that can be undone.

- prep_plans.study_days: days a week the learner means to study (the weekly rhythm; default 4 when NULL)
- prep_plans.checkin_dismissed_on: the day the learner dismissed the pace check-in (it stays away for 2 weeks)
- prep_plan_changes: each change made from the check-in (push the finish, trim extras, add time), with the plan's
  answers before it, so the latest can be undone

Revision ID: 0018_prep_pace
Revises: 0017_prep_timeline
Create Date: 2026-12-21
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0018_prep_pace"
down_revision = "0017_prep_timeline"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("prep_plans", sa.Column("study_days", sa.Integer, nullable=True))
    op.add_column("prep_plans", sa.Column("checkin_dismissed_on", sa.Text, nullable=True))
    op.create_table(
        "prep_plan_changes",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("user_id", sa.Text, nullable=False),
        sa.Column("kind", sa.Text, nullable=False),  # push | trim | add_time
        sa.Column("before_json", sa.Text, nullable=False),
        sa.Column("created_at", sa.Text, nullable=False),
        sa.Column("undone_at", sa.Text, nullable=True),
    )
    op.create_index("ix_prep_plan_changes_user", "prep_plan_changes", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_prep_plan_changes_user", table_name="prep_plan_changes")
    op.drop_table("prep_plan_changes")
    op.drop_column("prep_plans", "checkin_dismissed_on")
    op.drop_column("prep_plans", "study_days")
