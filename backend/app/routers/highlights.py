"""Highlights in guides, the cards made from them, and the few that come back each day."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from backend.app.content.prep import get_prep
from backend.app.services import highlights
from backend.app.services.auth import require_user

router = APIRouter(prefix="/api/highlights", tags=["highlights"], dependencies=[Depends(require_user)])


class HighlightIn(BaseModel):
    guide_id: str = Field(..., max_length=120, alias="guideId")
    anchor: str | None = Field(default=None, max_length=160)
    quote: str = Field(..., min_length=1, max_length=highlights.QUOTE_MAX)
    prefix: str = Field(default="", max_length=400)
    suffix: str = Field(default="", max_length=400)
    note: str = Field(default="", max_length=4000)

    model_config = {"populate_by_name": True}


class HighlightPatch(BaseModel):
    note: str | None = Field(default=None, max_length=4000)
    anchor: str | None = Field(default=None, max_length=160)
    quote: str | None = Field(default=None, max_length=highlights.QUOTE_MAX)
    prefix: str | None = Field(default=None, max_length=400)
    suffix: str | None = Field(default=None, max_length=400)


class CardIn(BaseModel):
    cloze: str = Field(..., min_length=1, max_length=highlights.QUOTE_MAX)


def _guide_title(gid: str) -> str | None:
    g = get_prep().guides.get(gid)
    return g.meta.title if g else None


@router.get("")
def list_highlights(guide_id: Annotated[str | None, Query(alias="guideId")] = None, user: dict = Depends(require_user)) -> dict:
    return {"highlights": highlights.list_highlights(user["id"], guide_id)}


@router.get("/today")
def today(user: dict = Depends(require_user)) -> dict:
    """A few highlights to recall today, with their guide titles. Declared before /{id}."""
    items = highlights.resurface(user["id"])
    return {"items": [{**h, "guideTitle": _guide_title(h["guideId"]) or h["guideId"]} for h in items]}


@router.post("", status_code=201)
def create(payload: HighlightIn, user: dict = Depends(require_user)) -> dict:
    if payload.guide_id not in get_prep().guides:
        raise HTTPException(status_code=404, detail=f"Guide '{payload.guide_id}' not found")
    try:
        h = highlights.create_highlight(user["id"], payload.guide_id, payload.anchor, payload.quote, payload.prefix,
                                        payload.suffix, payload.note)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    return {"highlight": h}


@router.patch("/{hid}")
def patch(hid: str, payload: HighlightPatch, user: dict = Depends(require_user)) -> dict:
    try:
        h = highlights.update_highlight(user["id"], hid, **payload.model_dump(exclude_unset=True))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    if not h:
        raise HTTPException(status_code=404, detail="Highlight not found")
    return {"highlight": h}


@router.delete("/{hid}")
def remove(hid: str, user: dict = Depends(require_user)) -> dict:
    if not highlights.delete_highlight(user["id"], hid):
        raise HTTPException(status_code=404, detail="Highlight not found")
    return {"deleted": True, "id": hid}


@router.put("/{hid}/card")
def make_card(hid: str, payload: CardIn, user: dict = Depends(require_user)) -> dict:
    """Turn the highlight into a fill-in-the-blank review card that hides ``cloze``."""
    try:
        h = highlights.make_card(user["id"], hid, payload.cloze)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    if not h:
        raise HTTPException(status_code=404, detail="Highlight not found")
    return {"highlight": h}


@router.delete("/{hid}/card")
def remove_card(hid: str, user: dict = Depends(require_user)) -> dict:
    h = highlights.remove_card(user["id"], hid)
    if not h:
        raise HTTPException(status_code=404, detail="Highlight not found")
    return {"highlight": h}
