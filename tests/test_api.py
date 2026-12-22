"""End-to-end backend tests for SystemCraft Studio FastAPI routes, Pydantic models & SQLite."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi import HTTPException

from backend.app.routers import curriculum, practice
from backend.app.services.curriculum_loader import get_store


@pytest.fixture()
def isolated_db(tmp_path: Path):
    db_file = tmp_path / "test_systemcraft.db"
    os.environ["SYSTEMCRAFT_DB_PATH"] = str(db_file)

    from backend.app.db.database import init_db
    from backend.app.main import create_app

    init_db(db_file)
    app = create_app()
    yield app
    os.environ.pop("SYSTEMCRAFT_DB_PATH", None)


def _register(username: str, password: str = "strongpassword123", **extra) -> dict:
    """Register a learner and return (user dict, bearer header)."""
    from backend.app.routers import auth as auth_router

    reg = auth_router.register_user(
        auth_router.RegisterIn.model_validate({"username": username, "password": password, **extra})
    )
    return {"user": reg["user"], "header": f"Bearer {reg['accessToken']}", "token": reg["accessToken"]}


@pytest.fixture()
def learner(isolated_db) -> dict:
    return _register("learner_one")["user"]


def test_fastapi_routes_registered_and_curriculum_loads(isolated_db, learner) -> None:
    paths = set(isolated_db.openapi()["paths"].keys())
    expected = {
        "/api/health",
        "/api/tracks",
        "/api/hld/overview",
        "/api/hld/modules",
        "/api/hld/modules/{module_id}",
        "/api/hld/lessons/{lesson_id}",
        "/api/hld/case-studies/{case_study_id}",
        "/api/hld/patterns",
        "/api/hld/foundations",
        "/api/hld/reference",
        "/api/hld/search",
        "/api/progress/lessons/{topic_id}",
        "/api/progress/summary",
        "/api/flashcards",
        "/api/flashcards/{card_id}/review",
        "/api/quizzes",
        "/api/quizzes/{question_id}/answer",
        "/api/estimator/calculate",
        "/api/estimator/runs",
        "/api/case-studies/{case_study_id}/rubric",
        "/api/auth/register",
        "/api/auth/login",
        "/api/auth/me",
        "/api/auth/preferences",
        "/api/auth/tokens",
        "/api/auth/tokens/{token_id}",
        "/api/progress/streak",
        "/api/notes",
        "/api/notes/{topic_id}",
        "/api/feedback",
        "/api/feedback/mine",
        "/api/admin/feedback",
        "/api/admin/feedback/{feedback_id}",
    }
    assert expected.issubset(paths)

    health = curriculum.health_check()
    assert health["status"] == "ok"
    assert health["readyLessons"] == 17
    assert health["readyCaseStudies"] == 13
    assert health["flashcards"] >= 55
    assert health["quizzes"] >= 55

    mods = curriculum.list_hld_modules()["modules"]
    assert len(mods) == 6
    assert mods[0]["moduleNumber"] == 1
    assert mods[5]["candidateRubric"]["staffPrincipal"]["signals"]

    ov = curriculum.get_hld_overview(user=learner)
    assert len(ov["layers"]) == 7

    for entry in ov["lessons"]:
        if entry["status"] == "ready":
            lesson = curriculum.get_hld_lesson(entry["id"])
            assert lesson["adaptiveLenses"]["intuition"]
            assert lesson["firstPrinciplesStory"]

    for entry in ov["caseStudies"]:
        if entry["status"] == "ready":
            cs = curriculum.get_hld_case_study(entry["id"])
            assert len(cs["deepDives"]) >= 2

    with pytest.raises(HTTPException) as exc:
        curriculum.get_hld_lesson("non-existent-lesson")
    assert exc.value.status_code == 404


def test_search_patterns_foundations_and_reference(isolated_db) -> None:
    assert len(curriculum.get_tracks()["tracks"]) == 3
    assert len(curriculum.get_patterns()["patterns"]) == 12
    assert len(curriculum.get_foundations()["ddiaChapterMap"]) == 12
    reference = curriculum.get_reference()
    assert len(reference["latencyBenchmarks"]) == 13
    assert reference["latencyBenchmarksMeta"]["asOf"]
    assert [row["level"] for row in reference["levelMapping"]["rows"]] == ["Junior", "Mid", "Senior", "Staff"]

    hits = curriculum.search_curriculum(q="raft")["results"]
    assert any(item["id"] == "replication-and-consensus" for item in hits)

    lsm_hits = curriculum.search_curriculum(q="lsm")["results"]
    assert any(item["id"] == "btrees-vs-lsm-trees" for item in lsm_hits)


def test_progress_sm2_quiz_estimator_and_rubric_persistence(isolated_db, learner) -> None:
    user = learner
    p = practice.save_lesson_progress(
        "caching-and-stampede",
        practice.LessonProgressIn.model_validate(
            {
                "kind": "lesson",
                "status": "completed",
                "completedSteps": [1, 2, 3, 4],
                "activeLens": "mechanics",
            }
        ),
        user=user,
    )
    assert p["status"] == "completed"
    assert p["activeLens"] == "mechanics"

    cards = practice.list_flashcards(topic_id="caching-and-stampede", layer=None, due_only=False, user=user)["flashcards"]
    assert len(cards) >= 2
    card_id = cards[0]["id"]

    rev1 = practice.review_flashcard(card_id, practice.FlashcardReviewIn(rating="good"), user=user)
    assert rev1["sm2"]["repetitions"] == 1
    assert rev1["sm2"]["intervalDays"] == 1

    rev2 = practice.review_flashcard(card_id, practice.FlashcardReviewIn(rating="easy"), user=user)
    assert rev2["sm2"]["repetitions"] == 2
    assert rev2["sm2"]["intervalDays"] >= 6

    quizzes = practice.list_quizzes(topic_id="caching-and-stampede", layer=None, user=user)["quizzes"]
    assert len(quizzes) >= 2
    q0 = quizzes[0]
    # The browser never receives the answer key or explanations before answering.
    for q in quizzes:
        assert "correctIndex" not in q
        assert "explanation" not in q
        assert "optionExplanations" not in q
        assert q["lastAttempt"] is None
    key = get_store().quizzes_by_id[q0["id"]].correct_index
    wrong = (key + 1) % len(q0["options"])
    miss = practice.submit_quiz_answer(
        q0["id"],
        practice.QuizAnswerIn.model_validate({"selectedIndex": wrong}),
        user=user,
    )
    assert miss["isCorrect"] is False
    assert miss["correctIndex"] == key
    assert len(miss["optionExplanations"]) == len(q0["options"])
    ans = practice.submit_quiz_answer(
        q0["id"],
        practice.QuizAnswerIn.model_validate({"selectedIndex": key}),
        user=user,
    )
    assert ans["isCorrect"] is True
    answered = practice.list_quizzes(topic_id="caching-and-stampede", layer=None, user=user)["quizzes"]
    revealed = next(q for q in answered if q["id"] == q0["id"])
    assert revealed["lastAttempt"]["isCorrect"] is True
    assert revealed["lastAttempt"]["correctIndex"] == key
    assert all(q["lastAttempt"] is None for q in answered if q["id"] != q0["id"])

    calc = practice.run_estimator(
        practice.CapacityCalcIn.model_validate(
            {
                "title": "URL Shortener Check",
                "dau": 20000000,
                "actionsPerUserPerDay": 20.0,
                "peakMultiplier": 3.0,
                "avgPayloadBytes": 500,
                "retentionYears": 5,
                "readSharePercent": 99.0,
                "replicationFactor": 3,
                "saveRun": True,
            }
        ),
        user=user,
    )
    # 400M actions a day ÷ 86,400 s (not ÷ 100,000, which gave 4,000).
    assert calc["metrics"]["avgQps"] == pytest.approx(4629.63, abs=0.01)
    assert len(calc["workedSteps"]) == 6

    runs = practice.list_saved_estimations(user=user)["runs"]
    assert len(runs) == 1

    practice.save_case_study_rubric(
        "url-shortener",
        practice.RubricSaveIn.model_validate(
            {"checkedCriteria": ["Identifies 100:1 read/write ratio"], "notes": "Nailed KGS", "score": 85}
        ),
        user=user,
    )
    assert practice.get_case_study_rubric("url-shortener", user=user)["score"] == 85

    summary = practice.get_progress_summary(user=user)
    assert summary["completedLessons"] == 1
    assert summary["quizzesCorrect"] == 1


def test_built_frontend_dist_served_and_api_404_guarded(isolated_db) -> None:
    from backend.app.core.config import FRONTEND_DIST_DIR

    assert (FRONTEND_DIST_DIR / "index.html").exists()
    spa_routes = [r for r in isolated_db.routes if getattr(r, "path", None) == "/{full_path:path}"]
    assert len(spa_routes) == 1
    serve_fn = spa_routes[0].endpoint

    index_resp = serve_fn("")
    assert index_resp.path.name == "index.html"

    with pytest.raises(HTTPException) as exc:
        serve_fn("api/unknown-route")
    assert exc.value.status_code == 404


def test_user_auth_tokens_isolation_streak_and_notes(isolated_db) -> None:
    from backend.app.routers import auth as auth_router
    from backend.app.routers import notes as notes_router
    from backend.app.services.auth import require_user

    reg = auth_router.register_user(
        auth_router.RegisterIn.model_validate(
            {
                "username": "alice_dev",
                "password": "strongpassword123",
                "displayName": "Alice Dev",
                "dailyGoal": 4,
            }
        )
    )
    assert reg["accessToken"]
    assert reg["user"]["username"] == "alice_dev"

    login = auth_router.login_user(auth_router.LoginIn(username="alice_dev", password="strongpassword123"))
    jwt_header = f"Bearer {login['accessToken']}"
    alice = require_user(authorization=jwt_header, x_study_token=None)
    assert alice["username"] == "alice_dev"
    assert alice["isGuest"] is False

    # Progress & Notes stay strictly isolated per user
    practice.save_lesson_progress(
        "outbox-and-cdc",
        practice.LessonProgressIn.model_validate(
            {"kind": "lesson", "status": "completed", "completedSteps": [1, 2], "activeLens": "mechanics"}
        ),
        user=alice,
    )
    bob = _register("bob_dev")["user"]
    alice_sum = practice.get_progress_summary(user=alice)
    bob_sum = practice.get_progress_summary(user=bob)
    assert alice_sum["completedLessons"] == 1
    assert bob_sum["completedLessons"] == 0

    # Personal sc_live_* token creation, auth resolution, and revocation
    created_tok = auth_router.create_personal_token(
        auth_router.CreateTokenIn.model_validate({"label": "CLI Notebook Sync", "expiresDays": 30}),
        user=alice,
    )
    raw_tok = created_tok["rawToken"]
    assert raw_tok.startswith("sc_live_")
    tok_user = require_user(authorization=f"Bearer {raw_tok}", x_study_token=None)
    assert tok_user["id"] == alice["id"]

    auth_router.revoke_personal_token(created_tok["token"]["id"], user=alice)
    with pytest.raises(HTTPException) as revoked:
        require_user(authorization=f"Bearer {raw_tok}", x_study_token=None)
    assert revoked.value.status_code == 401

    # Per-user Markdown notes CRUD & streak updates
    saved = notes_router.save_note(
        "outbox-and-cdc",
        notes_router.NoteSaveIn.model_validate(
            {
                "title": "Outbox WAL Notes",
                "contentMd": "# Outbox\n- Atomic `COMMIT` + `outbox` table.",
                "tags": ["DDIA Ch. 11", "CDC"],
                "pinned": True,
            }
        ),
        user=alice,
    )
    assert saved["note"]["pinned"] is True
    assert len(notes_router.list_notes(topic_id=None, q="WAL", user=alice)["notes"]) == 1
    assert len(notes_router.list_notes(topic_id=None, q="WAL", user=bob)["notes"]) == 0

    streak = practice.get_daily_streak(user=alice)
    assert streak["currentStreak"] >= 1
    assert streak["todayActions"] >= 2
    assert len(streak["heatmap"]) == 84

    assert notes_router.remove_note("outbox-and-cdc", user=alice)["deleted"] is True


def test_note_autosave_counts_once_a_day(isolated_db) -> None:
    """The editor saves on every pause, so the heatmap counts a note once a day, and only for real text."""
    from backend.app.routers import notes as notes_router

    user = _register("autosave_dev")["user"]

    def save(body: str, title: str = "Windows") -> None:
        notes_router.save_note(
            "scratch-1", notes_router.NoteSaveIn.model_validate({"title": title, "contentMd": body}), user=user
        )

    def notes_today() -> int:
        return practice.get_daily_streak(user=user)["todayActions"]

    save("")
    assert notes_today() == 0  # a blank new note is not study
    save("Shrink with a while")
    assert notes_today() == 1
    for body in ("Shrink with a while,", "Shrink with a while, not an if"):
        save(body)
    save("Shrink with a while, not an if", title="Sliding window")  # a retitle is not study either
    assert notes_today() == 1


def test_notes_attach_to_guides_problems_and_days(isolated_db) -> None:
    """A guide, problem or plan day can hold many notes, each with its section and quote; old keyed notes still work."""
    from backend.app.routers import notes as notes_router

    user = _register("margin_dev")["user"]
    create = lambda **kw: notes_router.create_note(notes_router.NoteCreateIn.model_validate(kw), user=user)["note"]

    a = create(sourceKind="guide", sourceId="dsa-sliding-window", anchor="sec-template", quote="shrink from the left", contentMd="while, not if")
    b = create(sourceKind="guide", sourceId="dsa-sliding-window", contentMd="second thought")
    create(sourceKind="problem", sourceId="group-anagrams", contentMd="sorted key")
    create(sourceKind="day", sourceId="w1d3", contentMd="")
    assert a["topicId"] != b["topicId"] and a["topicId"].startswith("note-")
    assert a["anchor"] == "sec-template" and a["quote"] == "shrink from the left"

    on_guide = notes_router.list_notes(source_kind="guide", source_id="dsa-sliding-window", user=user)["notes"]
    assert {n["topicId"] for n in on_guide} == {a["topicId"], b["topicId"]}
    assert len(notes_router.list_notes(source_kind="problem", user=user)["notes"]) == 1

    # Editing a note by its key keeps where it came from.
    edited = notes_router.save_note(a["topicId"], notes_router.NoteSaveIn.model_validate({"title": "t", "contentMd": "while!"}), user=user)["note"]
    assert (edited["sourceKind"], edited["sourceId"], edited["anchor"]) == ("guide", "dsa-sliding-window", "sec-template")

    # The older lesson drawer still keys a note by topic, and it is labelled as such.
    old = notes_router.save_note("outbox-and-cdc", notes_router.NoteSaveIn.model_validate({"contentMd": "x"}), user=user)["note"]
    assert (old["sourceKind"], old["sourceId"]) == ("topic", "outbox-and-cdc")
    loose = notes_router.save_note("scratch-1", notes_router.NoteSaveIn.model_validate({"contentMd": "y"}), user=user)["note"]
    assert (loose["sourceKind"], loose["sourceId"]) == ("loose", None)

    with pytest.raises(HTTPException):
        create(sourceKind="guide", contentMd="no source id")
    with pytest.raises(HTTPException):
        create(sourceKind="nowhere", sourceId="x")


def test_notebook_gathers_notes_and_attempt_notes_and_searches(isolated_db) -> None:
    """The Notes tab lists notes and attempt notes together, labelled by source, and search needs every word."""
    from backend.app.routers import notes as notes_router
    from backend.app.services import prep as prep_service

    user = _register("notebook_dev")["user"]
    notes_router.create_note(notes_router.NoteCreateIn.model_validate(
        {"sourceKind": "guide", "sourceId": "dsa-sliding-window", "contentMd": "shrink with a while loop"}), user=user)
    notes_router.create_note(notes_router.NoteCreateIn.model_validate(
        {"sourceKind": "day", "sourceId": "w1d3", "contentMd": "grouping clicked"}), user=user)
    prep_service.log_attempt(user["id"], "group-anagrams", 20, "hint", "edge-case", "empty string key")
    prep_service.log_attempt(user["id"], "two-sum-ii-input-array-is-sorted", 10, "clean", None, None)  # nothing to show

    items = notes_router.get_notebook(q="", user=user)["items"]
    by_kind = {(i["type"], i["sourceKind"]): i for i in items}
    assert len(items) == 3
    assert by_kind[("note", "guide")]["sourceLabel"].startswith("Sliding window") and by_kind[("note", "guide")]["track"] == "dsa"
    assert by_kind[("note", "day")]["sourceLabel"].startswith("Week 1, day 3")
    attempt = by_kind[("attempt", "problem")]
    assert attempt["mistakeLabel"] == "Missed an edge case" and attempt["text"] == "empty string key"

    assert [i["sourceKind"] for i in notes_router.get_notebook(q="while shrink", user=user)["items"]] == ["guide"]
    assert [i["type"] for i in notes_router.get_notebook(q="edge anagrams", user=user)["items"]] == ["attempt"]
    assert notes_router.get_notebook(q="while anagrams", user=user)["items"] == []


def test_legacy_db_migration_preserves_guest_progress(tmp_path: Path) -> None:
    """A pre-Alembic, single-user SQLite file is upgraded and then adopted by Alembic."""
    import sqlite3

    if os.environ.get("SYSTEMCRAFT_DATABASE_URL"):
        pytest.skip("SQLite legacy-file upgrade only")
    from backend.app.db.database import init_db, list_lesson_progress

    legacy_db = tmp_path / "legacy.db"
    os.environ["SYSTEMCRAFT_DB_PATH"] = str(legacy_db)
    try:
        with sqlite3.connect(legacy_db) as conn:
            conn.executescript(
                """
                CREATE TABLE lesson_progress (
                    topic_id TEXT PRIMARY KEY,
                    kind TEXT NOT NULL,
                    status TEXT NOT NULL,
                    completed_steps_json TEXT NOT NULL,
                    active_lens TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                INSERT INTO lesson_progress VALUES ('dns-and-cdn', 'lesson', 'completed', '[1,2,3]', 'intuition', '2026-01-01T00:00:00Z');
                """
            )
        init_db(legacy_db)
        migrated = list_lesson_progress("guest")
        assert migrated["dns-and-cdn"]["status"] == "completed"
    finally:
        os.environ.pop("SYSTEMCRAFT_DB_PATH", None)


def test_highlights_become_cards_and_come_back(isolated_db) -> None:
    """A highlight keeps its quote and context; a card from it hides one phrase and joins the review queue."""
    from datetime import datetime, timedelta, timezone

    from backend.app.routers import highlights as hl_router
    from backend.app.routers import review as review_router
    from backend.app.services import highlights as hl_service
    from backend.app.services import review as review_service

    user = _register("highlighter_dev")["user"]
    mk = lambda **kw: hl_router.create(hl_router.HighlightIn.model_validate(kw), user=user)["highlight"]

    h = mk(guideId="dsa-sliding-window", anchor="sec-template", quote="Shrink the window from the left while it is invalid",
           prefix="x" * 100, suffix="next words")
    assert h["id"].startswith("hl-") and len(h["prefix"]) == hl_service.CONTEXT_MAX and h["cloze"] is None
    with pytest.raises(HTTPException):
        mk(guideId="no-such-guide", quote="text")
    assert [x["id"] for x in hl_router.list_highlights(guide_id="dsa-sliding-window", user=user)["highlights"]] == [h["id"]]

    # A blank must be part of the line and must leave a cue.
    with pytest.raises(HTTPException):
        hl_router.make_card(h["id"], hl_router.CardIn(cloze="not in it"), user=user)
    with pytest.raises(HTTPException):
        hl_router.make_card(h["id"], hl_router.CardIn(cloze=h["quote"]), user=user)
    carded = hl_router.make_card(h["id"], hl_router.CardIn(cloze="from the left"), user=user)["highlight"]
    assert carded["cloze"] == "from the left"

    later = datetime.now(timezone.utc) + timedelta(days=2)
    due, _ = review_service.due_items(user["id"], now=later)
    item = next(i for i in due if i["item_ref"] == f"hl:{h['id']}")
    shown = review_router.present(item)
    assert shown and shown["kind"] == "recall" and "_____" in shown["prompt"] and "from the left" not in shown["prompt"]
    assert "==from the left==" in shown["back"]
    graded = review_router.grade_item(f"hl:{h['id']}", review_router.GradeIn(rating="good"), user=user)
    assert graded["intervalDays"] >= 1

    # Editing the line so the blank no longer fits drops the card; deleting the highlight removes everything.
    hl_router.patch(h["id"], hl_router.HighlightPatch(quote="Shrink until valid"), user=user)
    assert review_service.get_item(user["id"], f"hl:{h['id']}") is None
    hl_router.make_card(h["id"], hl_router.CardIn(cloze="valid"), user=user)
    hl_router.remove(h["id"], user=user)
    assert review_service.get_item(user["id"], f"hl:{h['id']}") is None

    # A few come back each day: the same ones all day.
    for i in range(5):
        mk(guideId="dsa-sliding-window", quote=f"line {i}")
    first = [x["id"] for x in hl_router.today(user=user)["items"]]
    again = [x["id"] for x in hl_router.today(user=user)["items"]]
    assert len(first) == hl_service.RESURFACE_PER_DAY and sorted(first) == sorted(again)

    # Highlights show in the Notebook.
    from backend.app.services.notebook import notebook
    nb = notebook(user["id"])["items"]
    assert sum(1 for i in nb if i["type"] == "highlight") == 5


def test_recall_questions_in_notes_become_cards(isolated_db) -> None:
    """Each filled-in **Q:**/**A:** pair in a note is a review card, kept in step as the note changes."""
    from datetime import datetime, timedelta, timezone

    from backend.app.routers import notes as notes_router
    from backend.app.routers import review as review_router
    from backend.app.services import review as review_service

    user = _register("recall_dev")["user"]
    note = notes_router.create_note(notes_router.NoteCreateIn.model_validate({
        "sourceKind": "guide", "sourceId": "dsa-sliding-window",
        "contentMd": "**Q:** When do you shrink?\n\n**A:** When the window breaks the rule.\n\n**Q:** Half done\n\n**A:** ",
    }), user=user)["note"]
    key = note["topicId"]
    assert review_service.get_item(user["id"], f"nq:{key}:0") and not review_service.get_item(user["id"], f"nq:{key}:1")

    later = datetime.now(timezone.utc) + timedelta(days=2)
    item = next(i for i in review_service.due_items(user["id"], now=later)[0] if i["item_ref"] == f"nq:{key}:0")
    shown = review_router.present(item)
    assert shown["prompt"] == "When do you shrink?" and shown["back"] == "When the window breaks the rule."

    notes_router.save_note(key, notes_router.NoteSaveIn.model_validate({"contentMd": "no questions now"}), user=user)
    assert review_service.get_item(user["id"], f"nq:{key}:0") is None
    notes_router.save_note(key, notes_router.NoteSaveIn.model_validate({"contentMd": "**Q:** a\n\n**A:** b"}), user=user)
    notes_router.remove_note(key, user=user)
    assert review_service.get_item(user["id"], f"nq:{key}:0") is None
