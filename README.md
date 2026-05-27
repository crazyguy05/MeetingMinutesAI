# MeetingMinutesAI

Upload meeting audio, get a **diarized transcript** and **structured AI-generated minutes** — title, overview, key points, decisions, and action items (with owners). Built with FastAPI, React, AssemblyAI, and Claude via OpenRouter.

---

## Highlights

- **Real auth** — JWT-based signup/login, bcrypt-hashed passwords, per-user data isolation.
- **Background pipeline** — uploads return instantly; transcription + summarization run in the background; the UI polls live status.
- **Speaker diarization** — AssemblyAI labels who said what.
- **Structured summaries** — map-reduce chunking lets the LLM handle long meetings without truncation; output conforms to a strict JSON schema.
- **Editable minutes** — summaries are LLM-generated guesses; users can correct and re-save.
- **Exports** — download Markdown minutes or plain-text transcripts.
- **Search** — full-text search over your own meetings (title, transcript, decisions, action items).
- **Hardened** — file size + MIME validation, pinned CORS, typed Pydantic responses, exception handlers, request logging, automatic temp-file cleanup.
- **Tested** — pytest suite covers auth, pipeline, isolation, validation, and exports with mocked external services.

---

## Architecture

```
React (Vite + Tailwind)
        │
        ▼  JSON over HTTPS
FastAPI ── auth router (JWT)
       │── meetings router (CRUD, upload, status, export)
       │── BackgroundTasks → pipeline
       │       │
       │       ├── S3        (audio + transcript blobs)
       │       ├── AssemblyAI (transcription + speaker labels)
       │       └── OpenRouter → Claude Haiku 4.5
       │              (map-reduce summarization → JSON schema)
       ▼
MongoDB (users, meetings)
```

### Layout

```
backend/
  config.py            # pydantic-settings (env-driven)
  database.py          # mongo client + indexes
  security.py          # bcrypt + JWT
  deps.py              # FastAPI dependencies (current_user)
  schemas.py           # Pydantic request/response models
  logging_config.py
  main.py              # app, CORS, exception handlers, lifespan
  routers/
    auth.py            # /auth/{signup,login,me}
    meetings.py        # /meetings, /meetings/{id}, status, summary, retry, exports
  services/
    s3.py
    transcription.py   # AssemblyAI wrapper, diarization
    summarization.py   # OpenRouter, chunking, strict JSON output
    meetings_repo.py   # all Mongo reads/writes for meetings
    pipeline.py        # orchestrates download → transcribe → summarize → persist
frontend/
  src/
    api.ts             # typed fetch client, JWT auto-attached
    auth.tsx           # AuthContext
    pages/             # Login, Signup, Dashboard, MeetingDetail
    components/        # Upload, MeetingCard, SummaryView, SummaryEditor, StatusPill, Layout
tests/                 # pytest, mongomock, fully mocked external services
```

---

## Getting started

### Prerequisites
- Python 3.12+
- Node 18+
- MongoDB running locally (or a connection string for Atlas)
- Accounts: **AssemblyAI** (free tier works), **OpenRouter** (any model with JSON support — defaults to `anthropic/claude-haiku-4.5`), **AWS S3** bucket

### 1. Backend

```bash
# install deps (uv recommended; pip works too)
uv pip install -e ".[dev]"

# copy env template and fill it in
cp .env.example .env
# edit .env: JWT_SECRET, MONGO_URI, AWS_*, ASSEMBLYAI_API_KEY, OPENROUTER_API_KEY

# run
uvicorn backend.main:app --reload
```

API docs at <http://127.0.0.1:8000/docs>.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Visit <http://localhost:5173>. The Vite dev server proxies `/api/*` → `http://127.0.0.1:8000/*`, so no CORS issues in dev.

### 3. Tests

```bash
pytest
```

Tests run with mocked S3, AssemblyAI, OpenRouter, and an in-memory MongoDB — no real services or credits consumed.

---

## API summary

| Method | Path                                | Auth | Purpose                         |
|--------|-------------------------------------|------|---------------------------------|
| POST   | `/auth/signup`                      | —    | Create account, returns JWT     |
| POST   | `/auth/login`                       | —    | Returns JWT                     |
| GET    | `/auth/me`                          | JWT  | Current user                    |
| POST   | `/meetings`                         | JWT  | Upload audio, kicks off pipeline|
| GET    | `/meetings?q=...`                   | JWT  | List meetings (own, searchable) |
| GET    | `/meetings/{id}`                    | JWT  | Full detail with transcript     |
| GET    | `/meetings/{id}/status`             | JWT  | Cheap status poll               |
| PUT    | `/meetings/{id}/summary`            | JWT  | Edit structured summary         |
| POST   | `/meetings/{id}/retry`              | JWT  | Re-run pipeline for failed runs |
| DELETE | `/meetings/{id}`                    | JWT  | Remove meeting                  |
| GET    | `/meetings/{id}/export.md`          | JWT  | Markdown export                 |
| GET    | `/meetings/{id}/transcript.txt`     | JWT  | Plain-text transcript           |

---

## Design notes

- **Why map-reduce summarization?** Long meetings blow past any single-call context. The summarizer splits the transcript on paragraph/sentence boundaries with overlap, summarizes each chunk to JSON, then makes one final pass that merges the partials into deduplicated minutes. A 1-hour meeting comes out as one clean set of action items, not five disjoint blobs.
- **Why structured JSON output?** Free-text markdown forces every downstream feature (editing, search, exports, integrations) to re-parse. A Pydantic `StructuredSummary` makes the whole product composable.
- **Why per-user S3 prefixes?** `uploads/{user_id}/{meeting_id}_…` makes object-level IAM straightforward later and prevents key collisions.
- **Why polling, not WebSockets?** Polling every 3 s is fine at this scale, much simpler to host, and survives serverless cold starts. WebSockets/SSE would be the obvious upgrade if multi-user collaboration is added.

---

## Roadmap

- Vector search across summaries (pgvector / Qdrant)
- Sharing links and team workspaces
- PDF export
- Notion / Slack integrations
- Resummarization with custom prompts ("exec brief", "engineering retro", etc.)
- Server-Sent Events to replace polling

---

## License

MIT
