"""Highlights: lines a learner marks in a guide, and the cards made from them.

- user_highlights: one marked passage. It is found again by its quote plus the text just before and
  after it (prefix, suffix), as in the W3C TextQuoteSelector, within its section (anchor). cloze is
  the phrase a review card hides; a highlight with a cloze has a review item ``hl:<id>``.
  shown_on and shown_count drive the few highlights the Today wrap-up brings back each day.

Revision ID: 0014_user_highlights
Revises: 0013_prep_exercise_attempts
Create Date: 2026-12-10
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0014_user_highlights"
down_revision = "0013_prep_exercise_attempts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "user_highlights",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("user_id", sa.Text, nullable=False),
        sa.Column("guide_id", sa.Text, nullable=False),
        sa.Column("anchor", sa.Text, nullable=True),
        sa.Column("quote", sa.Text, nullable=False),
        sa.Column("prefix", sa.Text, nullable=False, server_default=""),
        sa.Column("suffix", sa.Text, nullable=False, server_default=""),
        sa.Column("note", sa.Text, nullable=False, server_default=""),
        sa.Column("cloze", sa.Text, nullable=True),
        sa.Column("shown_on", sa.Text, nullable=True),
        sa.Column("shown_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_at", sa.Text, nullable=False),
        sa.Column("updated_at", sa.Text, nullable=False),
    )
    op.create_index("ix_user_highlights_guide", "user_highlights", ["user_id", "guide_id"])


def downgrade() -> None:
    op.drop_index("ix_user_highlights_guide", table_name="user_highlights")
    op.drop_table("user_highlights")
