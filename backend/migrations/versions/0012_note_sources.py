"""Notes say what they are about: user_notes.source_kind, source_id, anchor and quote.

source_kind is one of guide, problem, day, topic (an older lesson or case study) or loose.
A guide note can point at one section (anchor, the heading id the reader uses) and keep the text
it was written about (quote). topic_id stays the note's unique key per user; new notes get a
random key, so one guide or problem can hold many notes.

Revision ID: 0012_note_sources
Revises: 0011_prep_interview_date
Create Date: 2026-12-09
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0012_note_sources"
down_revision = "0011_prep_interview_date"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("user_notes", sa.Column("source_kind", sa.Text, nullable=False, server_default="loose"))
    op.add_column("user_notes", sa.Column("source_id", sa.Text, nullable=True))
    op.add_column("user_notes", sa.Column("anchor", sa.Text, nullable=True))
    op.add_column("user_notes", sa.Column("quote", sa.Text, nullable=True))
    # Notes written before this keyed one note to one lesson or case study by topic_id.
    op.execute(
        "UPDATE user_notes SET source_kind = 'topic', source_id = topic_id WHERE topic_id NOT LIKE 'scratch-%'"
    )
    op.create_index("ix_user_notes_source", "user_notes", ["user_id", "source_kind", "source_id"])


def downgrade() -> None:
    op.drop_index("ix_user_notes_source", table_name="user_notes")
    with op.batch_alter_table("user_notes") as batch:
        for col in ("quote", "anchor", "source_id", "source_kind"):
            batch.drop_column(col)
