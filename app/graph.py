from typing import Callable

from langgraph.graph import END, START, StateGraph

from app.agents.exporter import exporter_node
from app.agents.planner import planner_node
from app.agents.researcher import dedupe_node, search_node, summarize_node
from app.agents.reviewer import reviewer_node, route_after_review
from app.agents.writer import writer_node
from app.state import ResearchState


def build_graph():
    g = StateGraph(ResearchState)
    g.add_node("planner", planner_node)
    g.add_node("search", search_node)
    g.add_node("dedupe", dedupe_node)
    g.add_node("summarize", summarize_node)
    g.add_node("writer", writer_node)
    g.add_node("reviewer", reviewer_node)
    g.add_node("exporter", exporter_node)

    g.add_edge(START, "planner")
    g.add_edge("planner", "search")
    g.add_edge("search", "dedupe")
    g.add_edge("dedupe", "summarize")
    g.add_edge("summarize", "writer")
    g.add_edge("writer", "reviewer")
    g.add_conditional_edges("reviewer", route_after_review, {"revise": "writer", "finish": "exporter"})
    g.add_edge("exporter", END)
    return g.compile()


GRAPH = build_graph()


def run_research(job_id: str, topic: str, max_tasks: int = 5,
                 on_step: Callable[[str], None] | None = None) -> dict:
    state: dict = {"job_id": job_id, "topic": topic, "max_tasks": max_tasks, "revisions": 0}
    for update in GRAPH.stream(state, stream_mode="updates"):
        for node, out in update.items():
            if on_step:
                on_step(node)
            state.update(out or {})
    return state
