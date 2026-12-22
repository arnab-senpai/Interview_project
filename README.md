# SystemCraft Studio — End-to-End Interview Prep Platform

An interactive, blueprint-styled engineering learning studio for **High-Level Design (HLD)**, **Low-Level Design (LLD)**, and **Coding Rounds** — built on a **Python (FastAPI + Pydantic v2 + SQLite)** backend and a **React + TypeScript** isometric blueprint frontend inspired by *Protocol Explorer* and the pedagogical style of *Designing Data-Intensive Applications (DDIA)* & *The Pragmatic Programmer*.

## Project Structure

```text
.
├── backend/
│   ├── requirements.txt            # FastAPI, Uvicorn, Pydantic v2, Pytest
│   ├── app/
│   │   ├── main.py                 # FastAPI app + SPA static serving + SQLite lifespan
│   │   ├── core/config.py          # Paths & DB configuration
│   │   ├── db/database.py          # SQLite persistence (progress, SM-2, quizzes, estimates, rubrics)
│   │   ├── schemas/hld.py          # Strict Pydantic v2 models
│   │   ├── services/               # Curriculum loader/search, SM-2 scheduler, Capacity Estimator
│   │   └── routers/                # /api/hld/*, /api/progress/*, /api/flashcards, /api/quizzes, /api/estimator/*
│   └── scripts/
│       └── validate_content.py     # Zero-dependency validator for all JSON datasets
├── frontend/
│   ├── package.json                # React 18, TypeScript, Vite, Lucide Icons
│   └── src/
│       ├── types/hld.ts            # Matching TypeScript interfaces
│       ├── api/client.ts           # Typed FastAPI client
│       └── components/             # IsometricCanvas, ExplorerWorkspace, CaseStudiesView, CapacityLabView, PracticeAndDdiaView, SearchModal
├── content/
│   └── build/                      # Build course: course.yaml, then one folder per open module
│                                   #   (words in module.yaml, lessons in *.md, pictures in scenes.yaml, the learner's kit, the failure rig, sprint answers and tests)
├── data/
│   ├── curriculum_tracks.json      # Track 1 (HLD active), Track 2 (LLD), Track 3 (Coding Rounds)
│   └── hld/
│       ├── curriculum_index.json             # 7 Layers · 32 Lessons (10 ready) · 30 Case Studies (5 ready)
│       ├── ddia_and_pragmatic_foundations.json # 12 DDIA chapters + 6 Pragmatic Programmer principles
│       ├── reference_numbers_and_rubric.json # 45-min framework, L3–L7 rubric, latency numbers, GenAI metrics
│       ├── patterns.json                     # 12 reusable HLD pattern playbooks
│       ├── practice/<topicId>.json           # Flashcards & graded quizzes, one file per topic
│       ├── lessons/                          # 10 interactive Explorer lessons (story + 3 lenses + isometric flow + chaos)
│       └── case_studies/                     # 5 tiered end-to-end case studies
└── tests/
    ├── test_hld_datasets.py        # Dataset & cross-reference integrity tests
    └── test_api.py                 # FastAPI routes, Pydantic models & SQLite persistence tests
```

## Running Locally

You need **Python 3.10 or newer** (CI uses 3.12), **Node.js 20 or newer** with npm, and Git. Docker is only needed if you want to run against Postgres.

### 1. Clone
```bash
git clone https://github.com/arnab-senpai/Interview_project.git
cd Interview_project
```

### 2. Backend environment
macOS / Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
```
Windows (PowerShell):
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1   # if blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
python -m pip install -r backend/requirements.txt
```

### 3. Local settings
Nothing is required for local development. Without `SYSTEMCRAFT_JWT_SECRET` the backend writes a dev secret to `backend/.jwt_secret` on first start, the default CORS list covers the Vite dev server, and without `SYSTEMCRAFT_DATABASE_URL` it uses SQLite. Set these in the terminal that runs the backend (the app does not read a `.env` file):

| | macOS / Linux | Windows (PowerShell) |
| --- | --- | --- |
| See the reviewer Feedback view | `export SYSTEMCRAFT_ADMIN_USERNAMES=yourname` | `$env:SYSTEMCRAFT_ADMIN_USERNAMES = "yourname"` |
| Offer "Continue as guest" (optional) | `export SYSTEMCRAFT_ALLOW_GUESTS=1` | `$env:SYSTEMCRAFT_ALLOW_GUESTS = "1"` |

Leave `SYSTEMCRAFT_ENV` unset locally; production mode also requires Postgres.

### 4. Run the backend
```bash
python -m uvicorn backend.app.main:app --reload --port 8000
```
On first start it creates the SQLite database at `backend/systemcraft.db` (WAL mode, so `-wal` and `-shm` files appear next to it). Stop the server and delete those three files to start from an empty database. Check it is up at `http://127.0.0.1:8000/api/health`.

To run against Postgres instead (what the alpha VM uses):
```bash
docker run -d --name systemcraft-pg -e POSTGRES_USER=systemcraft -e POSTGRES_PASSWORD=systemcraft -e POSTGRES_DB=systemcraft -p 5432:5432 postgres:16
export SYSTEMCRAFT_DATABASE_URL=postgresql://systemcraft:systemcraft@localhost:5432/systemcraft   # PowerShell: $env:SYSTEMCRAFT_DATABASE_URL = "..."
```
Alembic migrations run at startup (`backend/migrations`). To move an existing SQLite database across once: `python -m backend.scripts.copy_sqlite_to_postgres backend/systemcraft.db` (with `SYSTEMCRAFT_DATABASE_URL` set; it refuses to run if Postgres already holds learner data).

### 5. Run the frontend (second terminal, from the repo folder)
```bash
npm --prefix frontend ci
npm --prefix frontend run dev
```
Open `http://localhost:5173`. Vite proxies `/api/*` to FastAPI on port `8000`.

### 6. Create your account
On the sign-in screen pick the **Create Account** tab and use the username you put in `SYSTEMCRAFT_ADMIN_USERNAMES` (3–32 characters, password at least 6). Admins get a **Feedback** item in the nav.

### Single-server mode (FastAPI serves the built frontend)
```bash
npm --prefix frontend run build
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```
Open `http://127.0.0.1:8000`.

## Alpha Deployment (internal VM)

Every content and progress route requires sign-in; a missing or invalid token returns `401`. FastAPI serves the built frontend from the same origin, so no CORS is needed in production.

| Variable | Purpose |
| --- | --- |
| `SYSTEMCRAFT_ENV=production` | Turns on production checks: startup fails unless `SYSTEMCRAFT_JWT_SECRET` is set and at least 32 characters. |
| `SYSTEMCRAFT_JWT_SECRET` | Secret used to sign access tokens. Generate with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. |
| `SYSTEMCRAFT_CORS_ORIGINS` | Comma-separated allowed origins. Unset means the local dev origins; set it to an empty string for same-origin serving. |
| `SYSTEMCRAFT_ADMIN_USERNAMES` | Comma-separated usernames that can open the reviewer feedback view. |
| `SYSTEMCRAFT_ISSUES_URL` | Optional, e.g. `https://github.com/<owner>/<repo>/issues/new`. Adds a prefilled "GitHub issue" link to each report. |
| `SYSTEMCRAFT_DATABASE_URL` | Postgres URL, e.g. `postgresql://user:pass@host:5432/systemcraft`. Required when `SYSTEMCRAFT_ENV=production`. |
| `SYSTEMCRAFT_DB_PATH` | Optional SQLite file location for local development. The database runs in WAL mode with a 5 s busy timeout. |
| `SYSTEMCRAFT_ALLOW_GUESTS=1` | Offers "Continue as guest" on the sign-in screen. Off by default. A guest gets a signed HttpOnly cookie (10 new guests per IP per hour), is purged after 30 idle days, and their progress moves into the account they register or sign in to. |

Reviewers flag problems with the flag button on lesson steps, lenses, case study sections, flashcards and quizzes. Reports land in the `content_feedback` table with the content version they were made against.

## The plan (Plan tab)

The Plan tab is the home page: a dated path across DSA, LLD and HLD that fits the learner's timeline. Setup asks how long
they want to prepare (1, 2, 3, 4 or 6 months, or 3 to 26 weeks), when they start (any day; a start after Monday adds a
short first week), their time on a usual weekday and weekend day, and optionally where they stand per track. There is no
interview date.

- `backend/app/services/schedule.py` fits the syllabus: the 12-week day order in `days.yaml` is the spine; every task and
  problem has a priority (1 in every plan, 2 from about 2 months, 3 the full syllabus, 4 longer plans only). Priority 1
  always joins; lower priorities join in spine order, every track trimmed evenly, while the time lasts. The kept items
  are laid on the days in proportion to each day's time; Fridays and the last day carry no new work. Mocks get their
  own days, never two on one, the last finished a week before the end; one longer than a day is split into rounds. The
  first problem of a pattern carries the minutes of its lesson. Day titles come from the day's items. A track marked
  comfortable skips its `basics: true` tasks and easy non-essential problems; a track marked new gets no `coldFor` test and gets the `newTo` lessons, which nobody else sees; a task with `onlyLevels` is only in the plans of those target levels.
- The target level (`levels` in `plan.yaml`: SDE-1, SDE-2, Senior or Staff) sets the must list every plan keeps, what
  joins last and what is not asked at that level.
- `POST /api/prep/plan/preview` says what a timeline holds and leaves out before anything is saved.

- `content/prep/plan.yaml`: the 12 syllabus weeks, their focus, the weekly DSA target and the LLD, HLD and practice tasks, each with a `priority`. Its `condensed` list holds short lessons (`lld-patterns-essentials`, `hld-request-path-tour`) that stand in for the lessons they condense: a plan has the short lesson or the full ones, never both. Tasks default to Python; a task that uses Java must say why in `javaReason`.
- `content/prep/dsa.yaml`: 19 patterns in study order with LeetCode problems (ids are LeetCode slugs), each pattern with a `priority` and its `essential: true` problems. `core` problems are each week's target; `stretch` problems feed the mixed weeks 10 to 12.
- API under `/api/prep`: `PUT /plan` (`timelineWeeks`, `startDate`, `weekdayMinutes`, `weekendMinutes`, `trackLevels`), `POST /plan/preview`, `GET /today`, `GET /week?n=`, `GET /dsa`, `POST /problems/{id}/attempts`, `PUT /tasks/{id}`.
- Re-solves: failed or read the solution comes back in 1 day, a hint in 3, a clean first solve in 14, a clean re-solve in 7; two clean in a row retires the problem.
- `content/prep/guides/*.md`: pattern primers, LLD chapters and LLD problems, with front matter (`id`, `track`, `kind`, `minutes`, `summary`, `sources`, `lastVerified`). Every Python block runs in the tests. Tasks link to them with `guideId`.
- `content/prep/interactive/<guide id>/`: the interactive version of a guide (a three-lesson pilot). `lesson.yaml` holds the steps, and each step has its text and code beside it. `backend/app/content/interactive.py` explains the files, and `tests/test_interactive.py` runs every answer, example and setting.
- `content/prep/scenes/*.yaml`: concept scenes, step-through animations of objects messaging each other (cast on a small grid, steps that show, link, send a call, set a field, light code lines, and ask one predict question). A guide places one with a fenced block whose language is `scene` and whose only line is the scene id; the lint checks every step against the cast and the code.
- `content/prep/designs/*.yaml`: timed HLD write-ups (45 minutes, six parts, a 12-point rubric with two points per part, a reference answer per part, and 3 or 4 `followUps` asked after scoring). Tasks link to them with `designId`. The reference stays hidden until the write-up is submitted; the self-graded score (10+ solid, 7-9 ok, below 7 shaky) marks the task done and feeds HLD readiness. API: `GET /designs/{id}`, `POST /designs/{id}/writeups`, `PUT /writeups/{id}/grade`.
- The content lint checks that each week's `dsaTarget` matches its core problems, that every `topicId` exists, that weeks 1 and 2 have their guides, and that each design has exactly one task.
- `content/prep/drills.yaml`: 57 pattern recognition questions (our own short paraphrases) over the 19 patterns. A drill asks 10, missed ones first, each with the right pattern and three others. With a plan, a drill (and a mock's DSA round) draws only from the patterns the learner's own timeline has reached by its day; `drillUpToWeek` and `problemsUpToWeek` are the fallback without a plan; the score (90%+ solid, 70%+ ok) ticks the task. API: `POST /drills/sessions`, `POST /drills/sessions/{id}/answers`, `GET /drills/stats`.
- `content/prep/mocks.yaml`: four mock interviews (weeks 6, 9, 11, 12) and a 4-dimension rubric per round kind, scored 1 (strong no) to 4 (strong yes). Starting a mock picks an unattempted medium for each DSA round and makes a share link, `/mock-review/<token>`, where a colleague scores without an account; their scores count over self-scores. API: `POST /mocks/{id}/runs`, `PUT /mock-runs/{id}/rounds/{round}`, and the public `GET|PUT /api/mock-review/{token}`. Each round has a place to answer, saved as the learner types (`PUT /mock-runs/{id}/rounds/{round}/answer`), and the interviewer's page shows it. `content/prep/mock-guides/<mock>-<round>.yaml` holds the interviewer's hints, follow-up questions and signs of a strong answer, plus a sample answer; the learner gets it after scoring, and `tests/test_mock_guides.py` runs the sample code. The picked problem's pattern stays hidden until the round is scored.
- `checks` in the same file are the baselines and checkpoints (`checkId` on a plan task, page `/plan/check/<id>`): one clock over all items, which are a picked unseen problem, something to write from memory, or a design answered cold. Finishing logs each problem as an attempt and ticks the task. With `assessment: true` it is a 90-minute online assessment: it ends with a review of where the time went, and the learner's note for next time opens the following one. API: `GET /checks`, `POST /checks/{id}/runs`, `PUT /check-runs/{id}/answers`, `POST /check-runs/{id}/finish`.
- `content/prep/machine/<id>/` is one machine coding round (page `/plan/machine/<id>`): `build.yaml`, `brief.md`, tests in three stages (`must.py`, `hidden.py`, `surprise.py`, cut into features by `# == Title ==` lines), `helpers.py`, and `sample.py` with `notes.md`. The browser runs the tests in Pyodide, which has no real threads, so "two buyers" is tested by calling the shop from inside the payment step. `tests/test_machine.py` proves the sample passes and wrong builds fail for a clear reason. API: `GET /machine`, `POST /machine/{id}/runs`, `PUT /machine-runs/{id}`, `POST /machine-runs/{id}/results|finish`.
- `content/prep/repair/<id>/` is one broken project to download and repair (page `/plan/repair/<id>`): `project.yaml` lists the tests that fail and explains each planted bug, `start/` is the download, `fix/` holds the files of the reference fix, and `hidden/test_hidden.py` is given out when the clock stops. The projects use only the standard library. `tests/test_repair.py` runs each one and proves the planned failures and the fix; the repository's own test run skips the projects' tests (`pytest.ini`).
- `content/prep/stories.yaml` is the story bank for behavioural rounds (page `/plan/stories`): prompts, kinds of story, and the company values each can show. A story is saved as the note `story-<id>` with one heading per prompt, so the note is the only copy. API: `GET /stories`, `PUT /stories/{id}`.
- Problems of the mixed weeks (`stretch`) come without their pattern's name until an attempt is logged.
- `GET /api/prep/mistakes`: the mistake journal (every hint, solution, miss or tagged attempt, grouped by tag, plus drill misses), shown at `/plan/mistakes`.
- The Learn path (`content/paths/start-here.yaml`) follows one request layer by layer: on-ramp, edge and entry and service (layers 1-3), cache and storage (4-5), async and reliability (6-7), then guided designs.

## Writing chapters (content model v2)

Chapters live in `content/<track>/<topic>/topic.yaml`, with longer text in Markdown files next to it. A topic declares its numbers (inputs, formulas, presets), the parts and arrows its figures use, and its layers of blocks (prose, structuredTable, figure, trace, quiz, predict, spotTheBug, estimationWorksheet, designPrompt, ladder, rememberCard). The study path is `content/paths/start-here.yaml`.

```powershell
python backend/scripts/build_content.py --out data/build      # compile, validate and lint
python backend/scripts/build_content.py --update-lock         # after a deliberate change to a check
npm --prefix frontend run check:numbers                        # browser and server compute the same numbers
```

Answer keys stay on the server; checks are graded by `POST /api/attempts`. `content/grading.lock.json` stores a hash per checkable block, and CI fails if a check's question or answer changes without a `gradingVersion` bump. A learner who passed an older version sees "re-check suggested" and keeps their pass.

## Verification Tests

Run these with the virtual environment active, in a terminal without `SYSTEMCRAFT_ALLOW_GUESTS` set (one test checks that guests are off by default):
```bash
python backend/scripts/validate_content.py
npm --prefix frontend run build                  # one test checks that FastAPI serves frontend/dist
python backend/scripts/build_content.py --out data/build
npm --prefix frontend run check:numbers
python -m pytest -v
```
Set `SYSTEMCRAFT_TEST_DATABASE_URL` to a throwaway Postgres database to run the same suite on Postgres (CI runs both).
