"""Plans fit a timeline the learner picks instead of 12 fixed weeks and an interview date.

prep_plans gains timeline_weeks (3..26), weekday_minutes and weekend_minutes (time on a usual day) and
track_levels (JSON: dsa/lld/hld -> new | rusty | comfortable). Existing plans are converted: a plan with an
interview date gets the whole weeks from its start to the day before the interview (at least 3), others 12; the
hours a week become weekday and weekend time in the old 2 : 2.5 split, in 15-minute steps. interview_date stays
in the table, unused, so a downgrade loses nothing.

Revision ID: 0017_prep_timeline
Revises: 0016_shelf_reads
Create Date: 2026-12-21
"""

from __future__ import annotations

import math
from datetime import date

import sqlalchemy as sa
from alembic import op

revision = "0017_prep_timeline"
down_revision = "0016_shelf_reads"
branch_labels = None
depends_on = None


def _step(minutes: float) -> int:
    return max(30, min(240, int(round(minutes / 15) * 15)))


def upgrade() -> None:
    op.add_column("prep_plans", sa.Column("timeline_weeks", sa.Integer, nullable=True))
    op.add_column("prep_plans", sa.Column("weekday_minutes", sa.Integer, nullable=True))
    op.add_column("prep_plans", sa.Column("weekend_minutes", sa.Integer, nullable=True))
    op.add_column("prep_plans", sa.Column("track_levels", sa.Text, nullable=True))
    conn = op.get_bind()
    rows = conn.execute(sa.text("SELECT user_id, start_date, hours_per_week, interview_date FROM prep_plans")).fetchall()
    for user_id, start, hours, interview in rows:
        weeks = 12
        if interview:
            days = (date.fromisoformat(interview) - date.fromisoformat(start)).days
            weeks = max(3, min(26, math.ceil(days / 7)))
        unit = float(hours or 15) * 60 / 15  # 5 weekdays x 2 + 2 weekend days x 2.5
        conn.execute(
            sa.text("UPDATE prep_plans SET timeline_weeks = :w, weekday_minutes = :wd, weekend_minutes = :we"
                    " WHERE user_id = :u"),
            {"w": weeks, "wd": _step(unit * 2), "we": _step(unit * 2.5), "u": user_id},
        )


def downgrade() -> None:
    op.drop_column("prep_plans", "track_levels")
    op.drop_column("prep_plans", "weekend_minutes")
    op.drop_column("prep_plans", "weekday_minutes")
    op.drop_column("prep_plans", "timeline_weeks")
