"""A plan can be paused: prep_plans.paused_on is the day the break started (NULL while running).

Revision ID: 0010_prep_pause
Revises: 0009_prep_drills_mocks
Create Date: 2026-12-08
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0010_prep_pause"
down_revision = "0009_prep_drills_mocks"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("prep_plans", sa.Column("paused_on", sa.Text, nullable=True))


def downgrade() -> None:
    op.drop_column("prep_plans", "paused_on")
