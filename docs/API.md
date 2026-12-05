# API

Base URL: `http://localhost:8000` (interactive docs: `/docs`)

## POST /research
Start a research job (runs in the background).

Request:
```json
{ "topic": "Impact of quantum computing on modern cryptography", "max_tasks": 5 }
```
`max_tasks`: 1-8, default 5. Response `202`:
```json
{ "job_id": "a1b2c3d4e5f6", "status": "queued" }
```

## GET /research/{job_id}
Job status. `status`: `queued | running | completed | failed`.
```json
{
  "job_id": "a1b2c3d4e5f6",
  "topic": "Impact of quantum computing on modern cryptography",
  "status": "completed",
  "created_at": "2026-12-03T10:00:00+00:00",
  "progress": ["planner","search","dedupe","summarize","writer","reviewer","exporter"],
  "plan": [{"id":1,"question":"...","queries":["..."]}],
  "review": {"approved": true, "score": 9, "issues": [], "uncited_sources": []},
  "sources_count": 14,
  "files": {"md": "/research/a1b2c3d4e5f6/report?format=md",
            "pdf": "/research/a1b2c3d4e5f6/report?format=pdf"},
  "error": null
}
```
`404` if the job does not exist.

## GET /research
List all jobs from the current server session.

## GET /research/{job_id}/report?format=md|pdf
Download the report. `409` if the job is not completed yet, `404` if unknown.

## GET /health
`{"status": "ok"}`
