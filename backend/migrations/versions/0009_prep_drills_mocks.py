"""Pattern recognition drills and mock interviews for the 12-week plan.

- prep_drill_sessions: one drill run (the items picked and their options, as JSON).
- prep_drill_answers: one answer in a run: the pattern picked, whether it was right, how long it took.
- prep_mocks: one mock interview run: the problems picked for DSA rounds, the learner's own scores,
  and a share token a colleague uses to add their scores without an account.

Revision ID: 0009_prep_drills_mocks
Revises: 0008_prep_writeups
Create Date: 2026-12-08
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0009_prep_drills_mocks"
down_revision = "0008_prep_writeups"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "prep_drill_sessions",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("user_id", sa.Text, nullable=False),
        sa.Column("up_to_week", sa.Integer, nullable=False),
        sa.Column("items", sa.Text, nullable=False),  # JSON: [{itemId, options: [pattern ids]}]
        sa.Column("task_id", sa.Text, nullable=True),
        sa.Column("created_at", sa.Text, nullable=False),
    )
    op.create_table(
        "prep_drill_answers",
        sa.Column("session_id", sa.Text, primary_key=True),
        sa.Column("item_id", sa.Text, primary_key=True),
        sa.Column("user_id", sa.Text, nullable=False),
        sa.Column("chosen", sa.Text, nullable=False),
        sa.Column("correct", sa.Integer, nullable=False),
        sa.Column("ms", sa.Integer, nullable=False),
        sa.Column("answered_on", sa.Text, nullable=False),
        sa.Column("created_at", sa.Text, nullable=False),
    )
    op.create_index("idx_prep_drill_answers_user", "prep_drill_answers", ["user_id"])
    op.create_table(
        "prep_mocks",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("user_id", sa.Text, nullable=False),
        sa.Column("mock_id", sa.Text, nullable=False),
        sa.Column("share_token", sa.Text, nullable=False, unique=True),
        sa.Column("picks", sa.Text, nullable=False),  # JSON: round id -> LeetCode slug (DSA rounds)
        sa.Column("self_scores", sa.Text, nullable=True),  # JSON: round id -> {dimension: 1-4, note}
        sa.Column("peer_scores", sa.Text, nullable=True),  # JSON: same shape, plus reviewer name
        sa.Column("started_on", sa.Text, nullable=False),
        sa.Column("finished_at", sa.Text, nullable=True),
        sa.Column("created_at", sa.Text, nullable=False),
        sa.Column("updated_at", sa.Text, nullable=False),
    )
    op.create_index("idx_prep_mocks_user", "prep_mocks", ["user_id", "mock_id"])


def downgrade() -> None:
    op.drop_index("idx_prep_mocks_user", table_name="prep_mocks")
    op.drop_table("prep_mocks")
    op.drop_index("idx_prep_drill_answers_user", table_name="prep_drill_answers")
    op.drop_table("prep_drill_answers")
    op.drop_table("prep_drill_sessions")
