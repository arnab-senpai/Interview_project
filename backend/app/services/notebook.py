"""The Notebook: every note, plus the notes and mistakes logged with attempts, in one searchable list.

Notes keep their own rows; attempt notes stay in prep_attempts. This module only reads both and
labels each item with where it came from (a guide, a problem, a plan day), so the Notes tab can group
and filter them and link back.
"""

from __future__ import annotations

import re
from typing import Any

from backend.app.content.prep import PrepContent, get_prep
from backend.app.db.database import get_conn, list_user_notes
from backend.app.services.highlights import list_highlights

_DAY_ID = re.compile(r"^w(\d+)d(\d+)$")


def _source(content: PrepContent, kind: str, sid: str | None) -> tuple[str | None, str | None]:
    """A label for where an item came from, and its track (dsa, lld, hld) when known."""
    if not sid:
        return None, None
    if kind == "guide":
        g = content.guides.get(sid)
        return (g.meta.title, g.meta.track) if g else (content.guide_title(sid) or sid, None)
    if kind == "problem":
        if sid in content.problems:
            pattern, pr = content.problems[sid]
            return f"{pr.title} · {pattern.title}", "dsa"
        return sid, "dsa"
    if kind == "day":
        m = _DAY_ID.match(sid)
        if not m:
            return sid, None
        # Days belong to the learner's own timeline, so the 12-week syllabus cannot name them: the label stays plain.
        return f"Week {int(m.group(1))}, day {int(m.group(2))}", None
    if kind == "topic" and sid.startswith("story-") and content.stories:
        title = next((s.title for s in content.stories.stories if f"story-{s.id}" == sid), None)
        return (title, None) if title else (None, None)
    return None, None


def _words(q: str) -> list[str]:
    return [w for w in re.split(r"\W+", q.lower()) if w]


def _matches(item: dict[str, Any], words: list[str]) -> int:
    """0 when any word is missing; otherwise a rank where title and source hits count more than body hits."""
    head = " ".join(filter(None, [item.get("title"), item.get("sourceLabel"), " ".join(item.get("tags") or [])])).lower()
    body = " ".join(filter(None, [item.get("text"), item.get("quote"), item.get("mistakeLabel")])).lower()
    score = 0
    for w in words:
        in_head, in_body = w in head, w in body
        if not (in_head or in_body):
            return 0
        score += 3 if in_head else 1
    return score


def notebook(user_id: str, q: str = "") -> dict[str, Any]:
    content = get_prep()
    items: list[dict[str, Any]] = []
    for n in list_user_notes(user_id):
        label, track = _source(content, n["sourceKind"], n["sourceId"])
        items.append({
            "type": "note",
            "key": n["topicId"],
            "title": n["title"],
            "text": n["contentMd"],
            "quote": n["quote"],
            "tags": n["tags"],
            "pinned": n["pinned"],
            "sourceKind": n["sourceKind"],
            "sourceId": n["sourceId"],
            "anchor": n["anchor"],
            "sourceLabel": label,
            "track": track,
            "createdAt": n["createdAt"],
            "updatedAt": n["updatedAt"],
        })

    labels = {m.id: m.label for m in content.plan.mistake_tags}
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, problem_id, attempted_on, result, mistake, note, created_at FROM prep_attempts"
            " WHERE user_id = ? AND (note IS NOT NULL AND note <> '' OR mistake IS NOT NULL)",
            (user_id,),
        ).fetchall()
    for a in rows:
        label, track = _source(content, "problem", a["problem_id"])
        title = content.problems[a["problem_id"]][1].title if a["problem_id"] in content.problems else a["problem_id"]
        items.append({
            "type": "attempt",
            "key": f"attempt-{a['id']}",
            "title": title,
            "text": a["note"] or "",
            "quote": None,
            "tags": [],
            "pinned": False,
            "sourceKind": "problem",
            "sourceId": a["problem_id"],
            "anchor": None,
            "sourceLabel": label,
            "track": track,
            "result": a["result"],
            "mistake": a["mistake"],
            "mistakeLabel": labels.get(a["mistake"]) if a["mistake"] else None,
            "createdAt": a["created_at"],
            "updatedAt": a["created_at"],
        })

    for h in list_highlights(user_id):
        label, track = _source(content, "guide", h["guideId"])
        items.append({
            "type": "highlight",
            "key": h["id"],
            "title": label or h["guideId"],
            "text": h["note"],
            "quote": h["quote"],
            "tags": [],
            "pinned": False,
            "sourceKind": "guide",
            "sourceId": h["guideId"],
            "anchor": h["anchor"],
            "sourceLabel": label,
            "track": track,
            "cloze": h["cloze"],
            "createdAt": h["createdAt"],
            "updatedAt": h["updatedAt"],
        })

    words = _words(q)
    if words:
        ranked = [(s, i) for i in items if (s := _matches(i, words))]
        # Best match first; among equal ranks, the newest first (both sorts are stable).
        ranked.sort(key=lambda si: si[1]["updatedAt"], reverse=True)
        ranked.sort(key=lambda si: si[0], reverse=True)
        items = [i for _, i in ranked]
    else:
        items.sort(key=lambda i: i["updatedAt"], reverse=True)
    return {"items": items, "query": q}
