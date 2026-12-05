from app import llm

SYSTEM = "You are a research planner. Break a topic into focused, non-overlapping research tasks."


def planner_node(state: dict) -> dict:
    n = state.get("max_tasks", 5)
    topic = state["topic"]
    prompt = f"""Topic: {topic}
Create a research plan with at most {n} tasks. JSON schema:
{{"objective": "one sentence", "tasks": [{{"id": 1, "question": "...", "queries": ["web search query", "..."]}}]}}
Each task needs 1-3 specific web search queries."""
    data = llm.chat_json(SYSTEM, prompt)

    tasks = []
    for i, t in enumerate(data.get("tasks", [])[:n], 1):
        question = t.get("question") or topic
        queries = [q for q in t.get("queries", []) if isinstance(q, str)][:3] or [question]
        tasks.append({"id": i, "question": question, "queries": queries})
    if not tasks:
        tasks = [{"id": 1, "question": topic, "queries": [topic]}]
    return {"plan": tasks, "objective": data.get("objective") or topic}
