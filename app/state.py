from typing import Any, TypedDict


class ResearchState(TypedDict, total=False):
    job_id: str
    topic: str
    max_tasks: int
    objective: str
    plan: list[dict[str, Any]]      # [{id, question, queries}]
    raw_sources: list[dict[str, Any]]
    sources: list[dict[str, Any]]   # deduplicated, numbered [{id,title,url,content,task_ids}]
    findings: dict[int, str]        # task_id -> cited summary
    report: str
    review: dict[str, Any]
    revisions: int
    files: dict[str, str]
