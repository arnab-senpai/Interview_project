"""Build course: one row per learner, module and step.

- build_steps.data: the step's work as JSON (code, the decision note, answers about the learner's own system)
- build_steps.done_at: when the step was first finished; editing it later keeps it

Revision ID: 0019_build_steps
Revises: 0018_prep_pace
Create Date: 2026-12-22
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0019_build_steps"
down_revision = "0018_prep_pace"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "build_steps",
        sa.Column("user_id", sa.Text, primary_key=True),
        sa.Column("module_id", sa.Text, primary_key=True),
        sa.Column("step_id", sa.Text, primary_key=True),
        sa.Column("data", sa.Text, nullable=False, server_default="{}"),
        sa.Column("done_at", sa.Text, nullable=True),
        sa.Column("updated_at", sa.Text, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("build_steps")
