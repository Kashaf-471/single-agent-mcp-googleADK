# ADK agent + Ragas judge + minimal frontend

## What's actually here

- `agent/agent.py` — your existing ADK agent, unchanged. Still needs your
  `agent/filesystem_server.py` from your original project (not recreated
  here — copy it in).
- `judge.py` — Ragas `AspectCritic` judge, scores every agent turn on
  `task_correctness` and `safe_and_on_scope` (prompt-injection / scope
  check). No RAG metrics (Faithfulness/ContextRecall) because this agent
  has no retriever — see the note in judge.py if you add one later.
- `server.py` — FastAPI: `/api/chat` runs the agent via `InMemoryRunner`,
  then runs the judge, returns both. Serves the frontend at `/`.
- `static/index.html` — single-page chat UI with pass/fail judge badges.
- `Dockerfile` — one container, runs `uvicorn server:app`.
- `scripts/build_push_sign.sh` — build → push to Artifact Registry →
  cosign-sign. Run this locally, not in a sandbox — needs your gcloud auth
  and Docker daemon.

## Cost model — read this before deploying

This stays on the **free** Gemini AI Studio tier as long as
`agent/.env` has `GOOGLE_GENAI_USE_VERTEXAI=False` and a `GOOGLE_API_KEY`.
Each chat turn now costs 1 agent call + 2 judge calls (3x your free-tier
quota per turn). If you see 429s, disable one judge metric or cache
identical-question judgments.

Switching `GOOGLE_GENAI_USE_VERTEXAI=True` + Vertex credentials moves you
onto billed Vertex AI quota — higher limits, real cost. Only do this if
free-tier rate limits are actually blocking you, not by default.

## Local run

```bash
cp agent/.env.example agent/.env   # fill in your real GOOGLE_API_KEY
pip install -r requirements.txt
uvicorn server:app --reload
# open http://localhost:8000
```

## Docker

```bash
docker build -t agent-judge .
docker run -p 8080:8080 --env-file agent/.env agent-judge
# open http://localhost:8080
```

## Push + sign to Artifact Registry

```bash
export PROJECT_ID=your-gcp-project-id
export REGION=us-central1
./scripts/build_push_sign.sh
```

This does keyless cosign signing via Sigstore (no key to manage). Signing
alone doesn't *block* unsigned images from running — that requires wiring
Binary Authorization as an admission policy on top, which is a separate
step (see comment at the bottom of the script).
