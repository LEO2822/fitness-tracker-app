# Fitness Tracker App

A local-first AI fitness coach. **FastAPI** + **SQLite** backend with structured-output streaming via Pydantic-AI, and a **SvelteKit** + **Svelte 5 runes** frontend that streams the coach's reply token-by-token, persists conversations on the server, and gates the UI on backend reachability.

Features at a glance:

- Streaming markdown reply (`text` SSE deltas) plus a structured plan / next-steps / chips / safety summary at the end of every turn.
- Conversation persistence in local SQLite via SQLAlchemy 2.x async + Alembic. Each conversation auto-titles from the first turn using the same model.
- Conversation history browser in the coach panel (`+` for a new chat, history toggle to switch between past conversations).
- Backend reachability probe with `loading` / `ready` / `offline` states, manual retry, and an `AbortController` on every fetch / SSE stream so unmounting the panel never leaks connections.
- Server-side safety guardrails (regex pre-checks on user input + model output) running on a thread pool so they never block the event loop.
- Log-out flow that wipes the local browser state and returns to onboarding.

## Prerequisites

| Tool                | Version           | Why                                              |
| ------------------- | ----------------- | ------------------------------------------------ |
| Python              | 3.13              | Backend runtime                                  |
| [`uv`][uv]          | ≥ 0.4             | Python project + dependency manager (no `pip`)   |
| [`bun`][bun]        | ≥ 1.1             | Frontend package manager + Vite/Vitest runner    |
| Gemini API key      | optional for boot | Required to actually talk to the model           |

The app runs and the UI loads without a Gemini key — only `/api/coach/stream` will respond with a configuration error until the key is set.

[uv]: https://docs.astral.sh/uv/getting-started/installation/
[bun]: https://bun.sh/docs/installation

## First-time setup

```sh
git clone https://github.com/<owner>/fitness-tracker-app.git
cd fitness-tracker-app

# Backend deps (creates .venv automatically; do not edit pyproject.toml by hand)
uv sync

# Frontend deps
cd frontend && bun install && cd ..
```

Create a `.env` at the repository root for the backend:

```sh
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-3-flash-preview
GEMINI_FALLBACK_MODELS=gemini-flash-latest,gemini-2.5-flash
DATABASE_URL=sqlite+aiosqlite:///./data/coach.db
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173
```

All of the above have safe defaults except `GEMINI_API_KEY` — only override what you need. Defaults live in [`coach_backend/settings.py`](coach_backend/settings.py).

For the frontend, only set this if the backend isn't on `http://localhost:8000`:

```sh
# frontend/.env
PUBLIC_API_BASE_URL=http://localhost:8000
```

## Running the app

You'll need two terminals.

**Backend** (port `8000`):

```sh
uv run fastapi dev coach_backend/main.py
```

The lifespan hook runs `alembic upgrade head` automatically on first boot, creating `data/coach.db`. If you ever want to do it manually:

```sh
uv run alembic upgrade head
```

**Frontend** (port `5173`):

```sh
cd frontend
bun run dev
```

Open http://localhost:5173. The shell shows a `LOADING.` screen while it probes `/health`, then either renders the app or `BACKEND OFFLINE — Backend needed.` with a retry button.

## Project layout

```
.
├── coach_backend/             # FastAPI app
│   ├── main.py                # routes, SSE encoding, lifespan, CORS
│   ├── service.py             # streaming text-pass + structured-pass agents, title generation
│   ├── safety.py              # regex pre-/post-check guardrails
│   ├── db.py                  # async engine, session deps, run_migrations()
│   ├── db_models.py           # SQLAlchemy ORM tables (Conversation, Message)
│   ├── repositories.py        # query helpers used by routes
│   ├── models.py              # Pydantic request / response / SSE event schemas
│   └── settings.py            # pydantic-settings, env-driven config
├── alembic/                   # async-ready alembic env
│   └── versions/              # migrations (start at 0001_init_conversations.py)
├── alembic.ini
├── data/                      # local SQLite (.gitignored)
├── tests/                     # pytest + httpx ASGI integration tests
├── frontend/
│   ├── src/lib/
│   │   ├── coach.ts           # SSE client, conversation API helpers
│   │   ├── backend.svelte.ts  # health-probe store
│   │   ├── store.svelte.ts    # local-first profile / activity / conversation-id store
│   │   └── components/        # CoachPanel, BackendOffline, BackendLoading, ...
│   ├── src/routes/            # SvelteKit pages
│   └── vitest.config.ts
└── pyproject.toml             # backend deps (managed via `uv add` / `uv remove`)
```

## Tests, linting, type-checking

Backend:

```sh
uv run pytest                  # 30 integration tests
uv run ruff check
uv run ruff format
uv run ty check coach_backend tests
```

Frontend:

```sh
cd frontend
bun run test                   # vitest, 11 tests
bun run lint                   # prettier --check + eslint
bun run format                 # prettier --write
bun run check                  # svelte-kit sync + svelte-check
```

CI-equivalent before opening a PR:

```sh
uv run pytest && uv run ty check coach_backend tests && uv run ruff check
( cd frontend && bun run lint && bun run test && bun run check )
```

## Useful endpoints

- `GET  /health` — `{ status, db, ts }`. Used by the frontend probe.
- `POST /api/coach/stream` — SSE: `text` deltas, then `final` (full structured output), then optionally `error`. Pass `conversationId` to persist the turn.
- `POST /api/conversations` / `GET /api/conversations` — create + list.
- `GET  /api/conversations/{id}/messages` — paginated history.
- `POST /api/coach/safety-check` — regex-only safety verdict.

## Conventions / contributor notes

- **Backend deps**: never edit `pyproject.toml` by hand — use `uv add <pkg>` (and `uv add --dev <pkg>` for dev-only deps). Always run scripts via `uv run <file>` (no `python` prefix).
- **Frontend deps**: use `bun add` / `bun add -d`. Don't introduce `npm` or `pnpm`.
- **Verification before commit**: lint + format + tests on both stacks. `bun run dev` and `bun run build` are *not* part of CI; only the lint/format/test/check commands above are.
- **No commits with AI/Claude attribution lines** in the message body. Subjects are short and descriptive (see `git log` for style).
- **Database files** (`data/`, `*.db`, `*.db-journal`) are git-ignored.

## Troubleshooting

- **`Backend needed.` won't go away** — the FastAPI server is unreachable. Check the backend terminal, then click *Retry*. The probe times out after 3 s and polls every 5 s while offline.
- **`GEMINI_API_KEY is not configured in local .env.`** in the SSE response — set the key in `.env` and restart the backend. The rest of the app still works without it.
- **`No module named 'greenlet'` / async SQLAlchemy errors** — run `uv sync` again; `greenlet` is a required transitive dep of SQLAlchemy async.
- **`data/coach.db` doesn't appear** — the file is created on first request that touches the DB, or by the lifespan migration. Make at least one HTTP call (e.g. open the UI) and check `data/`.
- **CORS errors in the browser** — confirm the frontend origin (default `http://localhost:5173`) is in `CORS_ORIGINS`. The backend logs each rejected origin.
