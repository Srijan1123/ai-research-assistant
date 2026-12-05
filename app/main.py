
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse

from app.graph import run_research
from app.schemas import JobCreated, JobStatus, ResearchRequest

app = FastAPI(
    title="AI Research Assistant",
    version="1.0.0",
    description=(
        "Multi-agent research pipeline: plan -> search -> "
        "dedupe -> summarize -> write -> review -> export."
    ),
)

JOBS: dict[str, dict] = {}


def _run(job_id: str, req: ResearchRequest) -> None:
    job = JOBS[job_id]
    job["status"] = "running"

    try:
        state = run_research(
            job_id,
            req.topic,
            req.max_tasks,
            on_step=job["progress"].append,
        )

        review = state.get("review") or {}
        approved = bool(review.get("approved", False))

        job.update(
            status="completed",
            plan=state.get("plan"),
            review=review,
            quality_status=(
                "approved" if approved else "not_approved"
            ),
            sources_count=len(state.get("sources", [])),
            paths=state.get("files", {}),
            files={
                f: f"/research/{job_id}/report?format={f}"
                for f in state.get("files", {})
            },
        )

    except Exception as e:
        job.update(
            status="failed",
            quality_status="not_reviewed",
            error=f"{type(e).__name__}: {e}",
        )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/research", response_model=JobCreated, status_code=202)
def create_research(
    req: ResearchRequest,
    background: BackgroundTasks,
):
    job_id = uuid4().hex[:12]

    JOBS[job_id] = {
        "job_id": job_id,
        "topic": req.topic,
        "status": "queued",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "progress": [],
        "quality_status": "pending",
    }

    background.add_task(_run, job_id, req)

    return JobCreated(
        job_id=job_id,
        status="queued",
    )


@app.get("/research", response_model=list[JobStatus])
def list_research():
    return list(JOBS.values())


@app.get("/research/{job_id}", response_model=JobStatus)
def get_research(job_id: str):
    if job_id not in JOBS:
        raise HTTPException(404, "Job not found")

    return JOBS[job_id]


@app.get("/research/{job_id}/report")
def download_report(
    job_id: str,
    format: str = Query("md", pattern="^(md|pdf)$"),
):
    job = JOBS.get(job_id)

    if not job:
        raise HTTPException(404, "Job not found")

    if job["status"] != "completed":
        raise HTTPException(409, f"Job is {job['status']}")

    media = (
        "text/markdown"
        if format == "md"
        else "application/pdf"
    )

    return FileResponse(
        job["paths"][format],
        media_type=media,
        filename=f"report_{job_id}.{format}",
    )
