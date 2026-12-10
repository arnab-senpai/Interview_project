"""Judged lesson exercises: each Submit of a learner's code.

- prep_exercise_attempts: one Submit of an exercise in a lesson guide. The browser judges the code
  (Pyodide) and reports the result; the code is kept so the editor can reopen it on another device.
  stage is "base" for the exercise itself and "change" for its change request.

Revision ID: 0013_prep_exercise_attempts
Revises: 0012_note_sources
Create Date: 2026-12-10
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0013_prep_exercise_attempts"
down_revision = "0012_note_sources"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "prep_exercise_attempts",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("user_id", sa.Text, nullable=False),
        sa.Column("guide_id", sa.Text, nullable=False),
        sa.Column("exercise_key", sa.Text, nullable=False),
        sa.Column("stage", sa.Text, nullable=False),  # base | change
        sa.Column("language", sa.Text, nullable=False),
        sa.Column("code", sa.Text, nullable=False),
        sa.Column("passed", sa.Integer, nullable=False),  # 0/1: every test passed and no blocking check failed
        sa.Column("tests_passed", sa.Integer, nullable=False),
        sa.Column("tests_total", sa.Integer, nullable=False),
        sa.Column("findings", sa.Text, nullable=False),  # JSON list of design-check findings
        sa.Column("saw_answer", sa.Integer, nullable=False),  # 0/1: the answer was open before this Submit
        sa.Column("created_at", sa.Text, nullable=False),
    )
    op.create_index("idx_prep_exercise_attempts_user", "prep_exercise_attempts", ["user_id", "guide_id", "exercise_key"])


def downgrade() -> None:
    op.drop_index("idx_prep_exercise_attempts_user", table_name="prep_exercise_attempts")
    op.drop_table("prep_exercise_attempts")
