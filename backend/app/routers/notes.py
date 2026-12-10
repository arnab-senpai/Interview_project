"""Per-user Markdown study notes API scoped cleanly to lesson/case-study topics."""

from __future__ import annotations

from typing import Annotated


from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from backend.app.db.database import (
    NOTE_SOURCE_KINDS,
    create_user_note,
    delete_user_note,
    get_user_note,
    list_user_notes,
    upsert_user_note,
)
from backend.app.services.auth import require_user
from backend.app.services.highlights import drop_note_cards, sync_note_cards
from backend.app.services.notebook import notebook

router = APIRouter(prefix="/api/notes", tags=["notes"], dependencies=[Depends(require_user)])


def _uid(user: dict) -> str:
    return user["id"]


class NoteSaveIn(BaseModel):
    title: str = Field(default="", max_length=140)
    content_md: str = Field(default="", max_length=60000, alias="contentMd")
    tags: list[str] = Field(default_factory=list)
    pinned: bool = False

    model_config = {"populate_by_name": True}


class NoteCreateIn(BaseModel):
    source_kind: str = Field(default="loose", alias="sourceKind")
    source_id: str | None = Field(default=None, max_length=120, alias="sourceId")
    anchor: str | None = Field(default=None, max_length=160)
    quote: str | None = Field(default=None, max_length=600)
    title: str = Field(default="", max_length=140)
    content_md: str = Field(default="", max_length=60000, alias="contentMd")
    tags: list[str] = Field(default_factory=list)

    model_config = {"populate_by_name": True}


@router.get("")
def list_notes(
    topic_id: Annotated[str | None, Query()] = None,
    q: Annotated[str, Query()] = "",
    source_kind: Annotated[str | None, Query(alias="sourceKind")] = None,
    source_id: Annotated[str | None, Query(alias="sourceId")] = None,
    user: dict = Depends(require_user),
) -> dict:
    return {
        "notes": list_user_notes(_uid(user), topic_id=topic_id, q=q, source_kind=source_kind, source_id=source_id)
    }


@router.get("/notebook")
def get_notebook(q: Annotated[str, Query(max_length=200)] = "", user: dict = Depends(require_user)) -> dict:
    """Notes and attempt notes together, newest first, or best match first when searching. Declared before /{topic_id}."""
    return notebook(_uid(user), q=q)


@router.post("", status_code=201)
def create_note(payload: NoteCreateIn, user: dict = Depends(require_user)) -> dict:
    """Start a note about a guide (optionally one section of it), a problem, a plan day, or nothing in particular."""
    if payload.source_kind not in NOTE_SOURCE_KINDS:
        raise HTTPException(status_code=422, detail=f"sourceKind must be one of {', '.join(NOTE_SOURCE_KINDS)}")
    if payload.source_kind != "loose" and not (payload.source_id or "").strip():
        raise HTTPException(status_code=422, detail="sourceId is required unless the note is loose")
    note = create_user_note(
        _uid(user),
        source_kind=payload.source_kind,
        source_id=(payload.source_id or "").strip() or None,
        anchor=payload.anchor,
        quote=payload.quote,
        title=payload.title,
        content_md=payload.content_md,
        tags=payload.tags,
    )
    sync_note_cards(_uid(user), note)
    return {"note": note}


@router.get("/{topic_id}")
def get_note(topic_id: str, user: dict = Depends(require_user)) -> dict:
    note = get_user_note(_uid(user), topic_id)
    if note:
        return {"exists": True, "note": note}
    return {
        "exists": False,
        "note": {
            "id": 0,
            "topicId": topic_id,
            "title": topic_id,
            "contentMd": "",
            "tags": [],
            "pinned": False,
            "sourceKind": "topic",
            "sourceId": topic_id,
            "anchor": None,
            "quote": None,
            "createdAt": "",
            "updatedAt": "",
        },
    }


@router.put("/{topic_id}")
def save_note(topic_id: str, payload: NoteSaveIn, user: dict = Depends(require_user)) -> dict:
    saved = upsert_user_note(
        user_id=_uid(user),
        topic_id=topic_id,
        title=payload.title or topic_id,
        content_md=payload.content_md,
        tags=payload.tags,
        pinned=payload.pinned,
    )
    sync_note_cards(_uid(user), saved)
    return {"note": saved}


@router.delete("/{topic_id}")
def remove_note(topic_id: str, user: dict = Depends(require_user)) -> dict:
    deleted = delete_user_note(_uid(user), topic_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Note for topic '{topic_id}' not found")
    drop_note_cards(_uid(user), topic_id)
    return {"deleted": True, "topicId": topic_id}
