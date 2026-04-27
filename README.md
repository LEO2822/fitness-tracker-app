# Fitness Tracker App

AI fitness coach with a Python/FastAPI backend and SvelteKit frontend.

## Backend

Python is managed with `uv` from the repository root.

Create a local `.env` file with:

```sh
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-3-flash-preview
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

Useful commands:

```sh
uv run fastapi dev main.py
uv run pytest
uv run ruff check
uv run ruff format
```

## Frontend

The SvelteKit app lives in `frontend/` and uses Bun.

Set `PUBLIC_API_BASE_URL` when the FastAPI backend is not running on `http://localhost:8000`.

Useful commands:

```sh
cd frontend
bun run format
bun run lint
bun run check
```
