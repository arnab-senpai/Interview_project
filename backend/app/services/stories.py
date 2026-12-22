"""The story bank: one note per story, with a heading for each prompt. The note is the only copy, so a story written
here can be read, searched and edited in Notes, and the other way round."""

from __future__ import annotations

import re
from typing import Any

from backend.app.content.prep import StorySet, get_prep
from backend.app.db.database import get_user_note, upsert_user_note

MAX_CHARS = 20_000


def _key(story_id: str) -> str:
    return f"story-{story_id}"


def parse(bank: StorySet, text: str) -> tuple[dict[str, str], str]:
    """The answers by prompt id, and whatever else the learner wrote in the note."""
    by_label = {p.label.lower(): p.id for p in bank.prompts}
    answers: dict[str, list[str]] = {}
    extra: list[str] = []
    into = extra
    for line in text.splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            pid = by_label.get(m.group(1).lower())
            into = answers.setdefault(pid, []) if pid else extra
            if pid:
                continue
        into.append(line)
    return {k: "\n".join(v).strip() for k, v in answers.items()}, "\n".join(extra).strip()


def render(bank: StorySet, answers: dict[str, str], extra: str = "") -> str:
    parts = [f"## {p.label}\n\n{answers[p.id].strip()}" for p in bank.prompts if (answers.get(p.id) or "").strip()]
    return "\n\n".join(([extra] if extra else []) + parts)


def overview(user_id: str) -> dict[str, Any]:
    bank = get_prep().stories
    assert bank is not None
    stories = []
    for s in bank.stories:
        note = get_user_note(user_id, _key(s.id))
        answers, _ = parse(bank, note["contentMd"]) if note else ({}, "")
        filled = sum(1 for p in bank.prompts if answers.get(p.id))
        stories.append({"id": s.id, "title": s.title, "asked": s.asked, "find": s.find, "values": s.values,
                        "answers": answers, "ready": filled == len(bank.prompts), "started": filled > 0})
    return {"target": bank.target, "prompts": [p.model_dump() for p in bank.prompts], "stories": stories,
            "ready": sum(s["ready"] for s in stories)}


def save(user_id: str, story_id: str, answers: dict[str, str]) -> bool:
    """Write the answers into the story's note, keeping anything else in it. False for an unknown story."""
    bank = get_prep().stories
    story = next((s for s in bank.stories if s.id == story_id), None) if bank else None
    if not bank or not story:
        return False
    # A line that looks like a prompt's heading would start a new answer when the note is read back.
    labels = {p.label.lower() for p in bank.prompts}
    clean = {k: "\n".join(line.lstrip("# ") if line.lstrip("# ").strip().lower() in labels and line.startswith("##") else line
                          for line in v.splitlines()) for k, v in answers.items()}
    note = get_user_note(user_id, _key(story_id))
    extra = parse(bank, note["contentMd"])[1] if note else ""
    upsert_user_note(user_id, _key(story_id), note["title"] if note else story.title, render(bank, clean, extra),
                     note["tags"] if note else ["story"], note["pinned"] if note else False)
    return True
