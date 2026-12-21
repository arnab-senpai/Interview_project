"""Highlights and the review cards a learner makes: from a highlight, or from a note's recall questions.

A highlight is a passage marked in a guide. It keeps its quote plus a little text before and after it
(prefix, suffix) and its section id (anchor), so the reader can find it again after a guide is edited.

Plain highlighting helps memory only a little; recalling helps a lot. So a highlight can become a
fill-in-the-blank card: ``cloze`` is the phrase hidden on the card, and the card is a ``recall`` item
``hl:<id>`` in the one review queue. A note's ``**Q:** … **A:** …`` pairs become ``nq:<note key>:<n>``
items the same way, kept in step each time the note is saved.

The Today wrap-up brings back a few highlights a day, Readwise-style: older and less-shown ones are
more likely, and one shown today is not shown again tomorrow unless there is nothing else.
"""

from __future__ import annotations

import random
import re
import secrets
from datetime import date, datetime, timedelta, timezone
from typing import Any

from backend.app.db.database import get_conn, get_user_note, user_today, utc_now_iso

QUOTE_MAX = 600
CONTEXT_MAX = 64
FIRST_DUE_DAYS = 1
RESURFACE_PER_DAY = 3

_QA = re.compile(r"\*\*Q:\*\*[ \t]*(?P<q>.+?)\s*\n\s*\n?\s*\*\*A:\*\*[ \t]*(?P<a>.+?)(?=\n\s*\n|\n\s*\*\*Q:\*\*|\Z)", re.S)


def _serialize(r: Any) -> dict[str, Any]:
    return {
        "id": r["id"],
        "guideId": r["guide_id"],
        "anchor": r["anchor"],
        "quote": r["quote"],
        "prefix": r["prefix"],
        "suffix": r["suffix"],
        "note": r["note"],
        "cloze": r["cloze"],
        "createdAt": r["created_at"],
        "updatedAt": r["updated_at"],
    }


def _clean_cloze(quote: str, cloze: str | None) -> str | None:
    c = (cloze or "").strip()
    if not c:
        return None
    if c not in quote:
        raise ValueError("The hidden phrase must be part of the highlighted text")
    if c == quote.strip():
        raise ValueError("Leave some of the line showing, so the card gives a cue")
    return c


def list_highlights(user_id: str, guide_id: str | None = None) -> list[dict[str, Any]]:
    sql = "SELECT * FROM user_highlights WHERE user_id = ?"
    args: list[Any] = [user_id]
    if guide_id:
        sql += " AND guide_id = ?"
        args.append(guide_id)
    with get_conn() as conn:
        rows = conn.execute(sql + " ORDER BY created_at, id", tuple(args)).fetchall()
    return [_serialize(r) for r in rows]


def get_highlight(user_id: str, hid: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM user_highlights WHERE user_id = ? AND id = ?", (user_id, hid)).fetchone()
    return _serialize(row) if row else None


def create_highlight(user_id: str, guide_id: str, anchor: str | None, quote: str, prefix: str = "", suffix: str = "",
                     note: str = "") -> dict[str, Any]:
    quote = quote.strip()
    if not quote:
        raise ValueError("Select some text to highlight")
    hid = f"hl-{secrets.token_hex(8)}"
    now = utc_now_iso()
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO user_highlights (id, user_id, guide_id, anchor, quote, prefix, suffix, note, created_at, updated_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (hid, user_id, guide_id, anchor or None, quote[:QUOTE_MAX], prefix[-CONTEXT_MAX:], suffix[:CONTEXT_MAX],
             note.strip(), now, now),
        )
    out = get_highlight(user_id, hid)
    assert out is not None
    return out


def update_highlight(user_id: str, hid: str, **fields: Any) -> dict[str, Any] | None:
    """Change the note, or move the highlight after the guide changed (anchor, quote, prefix, suffix)."""
    cur = get_highlight(user_id, hid)
    if not cur:
        return None
    sets: dict[str, Any] = {}
    if fields.get("note") is not None:
        sets["note"] = str(fields["note"]).strip()
    if fields.get("quote") is not None:
        q = str(fields["quote"]).strip()[:QUOTE_MAX]
        if not q:
            raise ValueError("A highlight needs some text")
        sets["quote"] = q
        if cur["cloze"] and cur["cloze"] not in q:
            sets["cloze"] = None
    for k, limit, tail in (("prefix", CONTEXT_MAX, True), ("suffix", CONTEXT_MAX, False)):
        if fields.get(k) is not None:
            v = str(fields[k])
            sets[k] = v[-limit:] if tail else v[:limit]
    if "anchor" in fields and fields["anchor"] is not None:
        sets["anchor"] = fields["anchor"] or None
    if not sets:
        return cur
    sets["updated_at"] = utc_now_iso()
    cols = ", ".join(f"{k} = ?" for k in sets)
    with get_conn() as conn:
        conn.execute(f"UPDATE user_highlights SET {cols} WHERE user_id = ? AND id = ?", (*sets.values(), user_id, hid))
        if sets.get("cloze", "keep") is None:
            conn.execute("DELETE FROM review_items WHERE user_id = ? AND item_ref = ?", (user_id, f"hl:{hid}"))
    return get_highlight(user_id, hid)


def delete_highlight(user_id: str, hid: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM user_highlights WHERE user_id = ? AND id = ?", (user_id, hid))
        conn.execute("DELETE FROM review_items WHERE user_id = ? AND item_ref = ?", (user_id, f"hl:{hid}"))
    return cur.rowcount > 0


def _enroll(conn: Any, user_id: str, item_ref: str, topic_id: str, now: datetime) -> bool:
    if conn.execute("SELECT 1 FROM review_items WHERE user_id = ? AND item_ref = ?", (user_id, item_ref)).fetchone():
        return False
    stamp = now.isoformat()
    conn.execute(
        "INSERT INTO review_items (user_id, item_ref, topic_id, kind, grading_version, repetitions, interval_days,"
        " easiness_factor, due_at, last_rating, created_at, updated_at)"
        " VALUES (?, ?, ?, 'recall', 1, 0, 0, 2.5, ?, 'new', ?, ?)",
        (user_id, item_ref, topic_id, (now + timedelta(days=FIRST_DUE_DAYS)).isoformat(), stamp, stamp),
    )
    return True


def make_card(user_id: str, hid: str, cloze: str, now: datetime | None = None) -> dict[str, Any] | None:
    """Turn a highlight into a review card that hides ``cloze``; due tomorrow. Calling again changes the blank."""
    cur = get_highlight(user_id, hid)
    if not cur:
        return None
    c = _clean_cloze(cur["quote"], cloze)
    if not c:
        raise ValueError("Pick the words the card should hide")
    with get_conn() as conn:
        conn.execute("UPDATE user_highlights SET cloze = ?, updated_at = ? WHERE user_id = ? AND id = ?",
                     (c, utc_now_iso(), user_id, hid))
        _enroll(conn, user_id, f"hl:{hid}", cur["guideId"], now or datetime.now(timezone.utc))
    return get_highlight(user_id, hid)


def remove_card(user_id: str, hid: str) -> dict[str, Any] | None:
    if not get_highlight(user_id, hid):
        return None
    with get_conn() as conn:
        conn.execute("UPDATE user_highlights SET cloze = NULL, updated_at = ? WHERE user_id = ? AND id = ?",
                     (utc_now_iso(), user_id, hid))
        conn.execute("DELETE FROM review_items WHERE user_id = ? AND item_ref = ?", (user_id, f"hl:{hid}"))
    return get_highlight(user_id, hid)


def blanked(quote: str, cloze: str | None) -> str:
    if not cloze or cloze not in quote:
        return quote
    return quote.replace(cloze, "_____", 1)


# ---------------------------------------------------------------- recall questions in notes


def recall_pairs(content_md: str) -> list[tuple[str, str]]:
    """The ``**Q:** … **A:** …`` pairs of a note that have both a question and an answer."""
    out = []
    for m in _QA.finditer(content_md or ""):
        q, a = m.group("q").strip(), m.group("a").strip()
        if q and a:
            out.append((q, a))
    return out


def sync_note_cards(user_id: str, note: dict[str, Any], now: datetime | None = None) -> int:
    """Keep a note's recall questions in the review queue: one card per filled-in pair. Returns how many it has."""
    key = note["topicId"]
    n = len(recall_pairs(note.get("contentMd") or ""))
    topic = note.get("sourceId") or key
    with get_conn() as conn:
        rows = conn.execute("SELECT item_ref FROM review_items WHERE user_id = ? AND item_ref LIKE ?",
                            (user_id, f"nq:{key}:%")).fetchall()
        for r in rows:
            idx = r["item_ref"].rsplit(":", 1)[-1]
            if not idx.isdigit() or int(idx) >= n:
                conn.execute("DELETE FROM review_items WHERE user_id = ? AND item_ref = ?", (user_id, r["item_ref"]))
        for i in range(n):
            _enroll(conn, user_id, f"nq:{key}:{i}", topic, now or datetime.now(timezone.utc))
    return n


def drop_note_cards(user_id: str, note_key: str) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM review_items WHERE user_id = ? AND item_ref LIKE ?", (user_id, f"nq:{note_key}:%"))


def card_counts(user_id: str) -> dict[str, int]:
    with get_conn() as conn:
        hl = conn.execute("SELECT COUNT(*) AS n FROM review_items WHERE user_id = ? AND item_ref LIKE 'hl:%'", (user_id,)).fetchone()
        nq = conn.execute("SELECT COUNT(*) AS n FROM review_items WHERE user_id = ? AND item_ref LIKE 'nq:%'", (user_id,)).fetchone()
    return {"highlights": int(hl["n"]), "notes": int(nq["n"])}


def present_user_card(user_id: str, item: dict[str, Any], guide_title: Any) -> dict[str, Any] | None:
    """A review-queue entry for ``hl:`` and ``nq:`` items; None when what it came from is gone."""
    ref = item["item_ref"]
    base = {"itemRef": ref, "kind": "recall", "dueAt": item["due_at"], "isNew": item["last_rating"] == "new", "userMade": True}
    if ref.startswith("hl:"):
        h = get_highlight(user_id, ref[3:])
        if not h or not h["cloze"] or h["cloze"] not in h["quote"]:
            return None
        back = h["quote"].replace(h["cloze"], f"=={h['cloze']}==", 1)
        if h["note"]:
            back += f"\n\n**Why it matters:** {h['note']}"
        return {**base, "topicId": h["guideId"], "chapterTitle": f"Your highlight · {guide_title(h['guideId'])}",
                "prompt": blanked(h["quote"], h["cloze"]), "back": back, "anchor": h["anchor"]}
    if ref.startswith("nq:"):
        key, _, idx = ref[3:].rpartition(":")
        note = get_user_note(user_id, key)
        pairs = recall_pairs(note["contentMd"]) if note else []
        if not note or not idx.isdigit() or int(idx) >= len(pairs):
            return None
        q, a = pairs[int(idx)]
        where = guide_title(note["sourceId"]) if note["sourceKind"] == "guide" and note["sourceId"] else (note["title"] or "a note")
        return {**base, "topicId": note["sourceId"] or key, "chapterTitle": f"Your question · {where}", "prompt": q, "back": a}
    if ref.startswith("ki:"):
        return present_insight_card(user_id, ref[3:], base)
    return None


# ---------------------------------------------------------------- key insights from solved problems


def enroll_insight(user_id: str, problem_id: str, topic_id: str, now: datetime | None = None) -> bool:
    """One recall card per DSA problem, made the first time an attempt carries a "one line to remember".
    The card always shows the latest such line, so a better insight on a re-solve updates it."""
    with get_conn() as conn:
        return _enroll(conn, user_id, f"ki:{problem_id}", topic_id, now or datetime.now(timezone.utc))


def present_insight_card(user_id: str, problem_id: str, base: dict[str, Any]) -> dict[str, Any] | None:
    from backend.app.content.prep import get_prep  # content loads lazily; keeps this module free of it at import

    content = get_prep()
    if problem_id not in content.problems:
        return None
    with get_conn() as conn:
        row = conn.execute(
            "SELECT note FROM prep_attempts WHERE user_id = ? AND problem_id = ? AND note IS NOT NULL AND note <> ''"
            " ORDER BY created_at DESC LIMIT 1", (user_id, problem_id)).fetchone()
    if not row:
        return None
    pattern, pr = content.problems[problem_id]
    return {**base, "topicId": content.primers.get(pattern.id) or pattern.id,
            "chapterTitle": f"Your key insight · {pattern.title}",
            "prompt": f"{pr.title}: what is the one idea that solves it?",
            "back": f"{row['note']}\n\n**Pattern:** {pattern.title}"}


# ---------------------------------------------------------------- a few back each day


def resurface(user_id: str, n: int = RESURFACE_PER_DAY, now: datetime | None = None) -> list[dict[str, Any]]:
    """Today's few highlights to recall. The same ones all day; chosen at random, weighted toward old, rarely shown ones."""
    today: date = user_today(user_id, now)
    stamp_today = today.isoformat()
    with get_conn() as conn:
        rows = [dict(r) for r in conn.execute("SELECT * FROM user_highlights WHERE user_id = ?", (user_id,)).fetchall()]
    if not rows:
        return []
    picked = [r for r in rows if r["shown_on"] == stamp_today][:n]
    rest = [r for r in rows if r["shown_on"] != stamp_today]
    rng = random.Random(f"{user_id}:{stamp_today}")
    chosen: list[dict[str, Any]] = []
    while rest and len(picked) + len(chosen) < n:
        def weight(r: dict[str, Any]) -> float:
            seen = r["shown_on"] or r["created_at"][:10]
            try:
                age = max((today - date.fromisoformat(seen)).days, 0)
            except ValueError:
                age = 0
            yesterday = 0.1 if r["shown_on"] == (today - timedelta(days=1)).isoformat() else 1.0
            return (age + 1) / (int(r["shown_count"] or 0) + 1) * yesterday
        r = rng.choices(rest, weights=[weight(x) for x in rest], k=1)[0]
        rest.remove(r)
        chosen.append(r)
    if chosen:
        with get_conn() as conn:
            for r in chosen:
                conn.execute("UPDATE user_highlights SET shown_on = ?, shown_count = shown_count + 1 WHERE user_id = ? AND id = ?",
                             (stamp_today, user_id, r["id"]))
    return [_serialize(r) for r in picked + chosen]
