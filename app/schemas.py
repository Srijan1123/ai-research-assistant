from typing import Any

from pydantic import BaseModel, Field


class ResearchRequest(BaseModel):
    topic: str = Field(..., min_length=3, max_length=300,
                       examples=["Impact of quantum computing on modern cryptography"])
    max_tasks: int = Field(5, ge=1, le=8, description="Max research sub-tasks in the plan")


class JobCreated(BaseModel):
    job_id: str
    status: str


class JobStatus(BaseModel):
    job_id: str
    topic: str
    status: str                      # queued | running | completed | failed
    created_at: str
    progress: list[str] = []         # graph nodes finished so far
    plan: list[dict[str, Any]] | None = None
    review: dict[str, Any] | None = None
    quality_status: str | None = None
    sources_count: int | None = None
    files: dict[str, str] | None = None   # format -> download URL
    error: str | None = None
