from app import config, llm
from app.tools import search
from app.tools.dedupe import dedupe_sources

SYSTEM = (
    "You are a research analyst. Using ONLY the numbered sources provided, write 3-6 concise "
    "bullet-point findings answering the research question. Cite every claim inline as [n] "
    "using the source numbers. Never invent facts or numbers."
)


def search_node(state: dict) -> dict:
    results: list[dict] = []
    errors: list[str] = []
    for task in state["plan"]:
        for query in task["queries"]:
            try:
                for r in search.web_search(query):
                    results.append({**r, "task_ids": [task["id"]]})
            except Exception as e:  # keep going if one query fails
                errors.append(f"{query}: {e}")
    if not results:
        raise RuntimeError(f"Web search returned no results. Errors: {errors[:3]}")
    return {"raw_sources": results}


def dedupe_node(state: dict) -> dict:
    unique = dedupe_sources(state["raw_sources"], config.DEDUPE_THRESHOLD)
    for i, s in enumerate(unique, 1):
        s["id"] = i
    return {"sources": unique}


def summarize_node(state: dict) -> dict:
    findings: dict[int, str] = {}
    for task in state["plan"]:
        srcs = [s for s in state["sources"] if task["id"] in s["task_ids"]]
        if not srcs:
            findings[task["id"]] = "No sources found for this task."
            continue
        block = "\n\n".join(f"[{s['id']}] {s['title']}\n{s['content'][:1500]}" for s in srcs)
        findings[task["id"]] = llm.chat(
            SYSTEM, f"Research question: {task['question']}\n\nSOURCES:\n{block}"
        )
    return {"findings": findings}
