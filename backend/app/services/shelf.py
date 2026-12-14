"""The Engineer's shelf: outside papers, engineering articles and postmortems, each with our brief.

An entry is a guide (content/prep/shelf, kind "reading"), so highlights, notes and review cards work on it
the way they do on any guide. This module adds what a shelf needs on top: which entries a learner has read,
how much they marked in each, and which entries go with a path chapter or a timed design.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from typing import Any

from backend.app.content.prep import PrepContent
from backend.app.db.database import get_conn, user_today

TYPE_ORDER = {"paper": 0, "article": 1, "postmortem": 2, "reference": 3}


def entries(content: PrepContent) -> list[Any]:
    """Shelf guides in plan order: first suggested week, then type, then title."""
    shelf = [g for g in content.guides.values() if g.meta.read]
    return sorted(shelf, key=lambda g: (min(g.meta.read.weeks), TYPE_ORDER[g.meta.read.type], g.meta.title.lower()))


def _counts(user_id: str, ids: list[str]) -> tuple[dict[str, str], Counter, Counter, Counter]:
    if not ids:
        return {}, Counter(), Counter(), Counter()
    marks = ",".join("?" for _ in ids)
    with get_conn() as conn:
        reads = {r["guide_id"]: r["read_on"] for r in conn.execute(
            f"SELECT guide_id, read_on FROM shelf_reads WHERE user_id = ? AND guide_id IN ({marks})", (user_id, *ids)).fetchall()}
        hl_rows = conn.execute(
            f"SELECT guide_id, cloze FROM user_highlights WHERE user_id = ? AND guide_id IN ({marks})", (user_id, *ids)).fetchall()
        note_rows = conn.execute(
            f"SELECT source_id FROM user_notes WHERE user_id = ? AND source_kind = 'guide'"
            f" AND source_id IN ({marks})", (user_id, *ids)).fetchall()
    hl = Counter(r["guide_id"] for r in hl_rows)
    cards = Counter(r["guide_id"] for r in hl_rows if r["cloze"])
    notes = Counter(r["source_id"] for r in note_rows)
    return reads, hl, cards, notes


def guide_topics(path_entries: list[Any]) -> dict[str, str]:
    """A path chapter that is a prep guide (CAP, reliability, patterns) answers to its topic id on the shelf."""
    return {e.guide: e.topic for e in path_entries if getattr(e, "guide", None)}


def shelf_view(user_id: str, content: PrepContent, for_ref: str | None = None,
               guide_to_topic: dict[str, str] | None = None) -> list[dict[str, Any]]:
    """Every entry with the learner's state, or only those for one chapter, guide or timed design."""
    items = entries(content)
    if for_ref:
        ref = (guide_to_topic or {}).get(for_ref, for_ref)
        items = [g for g in items if ref in g.meta.read.topics or ref in g.meta.read.designs]
    reads, hl, cards, notes = _counts(user_id, [g.meta.id for g in items])
    out = []
    for g in items:
        gid = g.meta.id
        out.append({**g.json(with_body=False), "readOn": reads.get(gid), "highlights": hl[gid], "cards": cards[gid],
                    "notes": notes[gid]})
    return out


def set_read(user_id: str, guide_id: str, read: bool, now: datetime | None = None) -> dict[str, Any]:
    with get_conn() as conn:
        if not read:
            conn.execute("DELETE FROM shelf_reads WHERE user_id = ? AND guide_id = ?", (user_id, guide_id))
            return {"id": guide_id, "readOn": None}
        day = user_today(user_id, now).isoformat()
        conn.execute("INSERT INTO shelf_reads (user_id, guide_id, read_on) VALUES (?, ?, ?)"
                     " ON CONFLICT(user_id, guide_id) DO NOTHING", (user_id, guide_id, day))
        row = conn.execute("SELECT read_on FROM shelf_reads WHERE user_id = ? AND guide_id = ?", (user_id, guide_id)).fetchone()
    return {"id": guide_id, "readOn": row["read_on"]}


def read_on(user_id: str, guide_id: str) -> str | None:
    with get_conn() as conn:
        row = conn.execute("SELECT read_on FROM shelf_reads WHERE user_id = ? AND guide_id = ?", (user_id, guide_id)).fetchone()
    return row["read_on"] if row else None
