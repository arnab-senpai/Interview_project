"""Failure lab: incident drills from real postmortems, simulated in the browser.

The server sends the drills (content/lab) and keeps each learner's runs; the simulation itself runs
client-side, so a run is reported by the client when it ends.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.app.content.lab import get_lab
from backend.app.db.database import get_conn, record_daily_activity, utc_now_iso
from backend.app.services.auth import require_user

router = APIRouter(prefix="/api/lab", tags=["lab"], dependencies=[Depends(require_user)])


class ActionIn(BaseModel):
    id: str = Field(max_length=60)
    at: float = Field(ge=0, le=7200)
    ok: bool


class RunIn(BaseModel):
    resolved: bool
    sim_sec: int = Field(alias="simSec", ge=0, le=7200)
    actions: list[ActionIn] = Field(max_length=200)
    diagnosis_correct: bool = Field(alias="diagnosisCorrect")
    diagnosis_tries: int = Field(alias="diagnosisTries", ge=0, le=10)
    hints_used: int = Field(alias="hintsUsed", ge=0, le=20)

    model_config = {"populate_by_name": True}


def _runs(user_id: str, drill_id: str | None = None) -> list[dict[str, Any]]:
    sql = "SELECT * FROM lab_runs WHERE user_id = ?"
    args: list[Any] = [user_id]
    if drill_id:
        sql += " AND drill_id = ?"
        args.append(drill_id)
    with get_conn() as conn:
        rows = conn.execute(sql + " ORDER BY created_at, id", tuple(args)).fetchall()
    return [
        {
            "id": r["id"], "drillId": r["drill_id"], "resolved": bool(r["resolved"]), "simSec": r["sim_sec"],
            "actions": json.loads(r["actions"]), "diagnosisCorrect": bool(r["diagnosis_correct"]),
            "diagnosisTries": r["diagnosis_tries"], "hintsUsed": r["hints_used"], "at": r["created_at"],
        }
        for r in (dict(x) for x in rows)
    ]


def _summary(runs: list[dict[str, Any]]) -> dict[str, Any]:
    solved = [r["simSec"] for r in runs if r["resolved"]]
    return {"runs": len(runs), "solved": bool(solved), "bestSec": min(solved) if solved else None}


@router.get("/drills")
def list_drills(user: dict = Depends(require_user)) -> dict:
    runs = _runs(user["id"])
    out = []
    for d in get_lab().values():
        mine = [r for r in runs if r["drillId"] == d.id]
        out.append({**d.listing(), **_summary(mine)})
    return {"drills": out}


@router.get("/drills/{drill_id}")
def get_drill(drill_id: str, user: dict = Depends(require_user)) -> dict:
    d = get_lab().get(drill_id)
    if not d:
        raise HTTPException(status_code=404, detail="No such drill")
    runs = _runs(user["id"], drill_id)
    body = d.json()
    body.pop("checks", None)  # authoring tests: they list the winning plan
    return {"drill": body, "runs": runs[-5:], **_summary(runs)}


@router.post("/drills/{drill_id}/runs", status_code=201)
def post_run(drill_id: str, payload: RunIn, user: dict = Depends(require_user)) -> dict:
    d = get_lab().get(drill_id)
    if not d:
        raise HTTPException(status_code=404, detail="No such drill")
    known = {a.id for a in d.actions}
    if any(a.id not in known for a in payload.actions):
        raise HTTPException(status_code=422, detail="Unknown action in run")
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO lab_runs (id, user_id, drill_id, resolved, sim_sec, actions, diagnosis_correct,"
            " diagnosis_tries, hints_used, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (uuid.uuid4().hex, user["id"], drill_id, 1 if payload.resolved else 0, payload.sim_sec,
             json.dumps([a.model_dump() for a in payload.actions]), 1 if payload.diagnosis_correct else 0,
             payload.diagnosis_tries, payload.hints_used, utc_now_iso()),
        )
    record_daily_activity(user["id"], "lab")
    runs = _runs(user["id"], drill_id)
    return {"runs": runs[-5:], **_summary(runs)}
