"""A plan can aim at an interview date: prep_plans.interview_date (NULL when there is none).

The plan's length and DSA targets are derived from it and the hours a week; nothing else is stored.

Revision ID: 0011_prep_interview_date
Revises: 0010_prep_pause
Create Date: 2026-12-08
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0011_prep_interview_date"
down_revision = "0010_prep_pause"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("prep_plans", sa.Column("interview_date", sa.Text, nullable=True))


def downgrade() -> None:
    op.drop_column("prep_plans", "interview_date")
