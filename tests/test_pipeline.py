"""End-to-end graph test with the LLM and search mocked (no API keys needed)."""
from app import config, llm
from app.tools import search


def test_full_pipeline(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "OUTPUT_DIR", tmp_path)

    def fake_json(system, user):
        if "research planner" in system:
            return {"objective": "Test", "tasks": [
                {"id": 1, "question": "What is X?", "queries": ["what is x"]},
                {"id": 2, "question": "Why X?", "queries": ["why x"]}]}
        return {"approved": True, "score": 9, "issues": []}

    def fake_chat(system, user, temperature=0.2):
        if "report writer" in system:
            return ("# X Report\n\n## Executive Summary\nX matters [1].\n\n## Key Findings\n- A [1]\n- B [2]\n\n"
                    "## Detailed Analysis\nDetails [1][2].\n\n## Conclusion\nDone [2].")
        return "- finding [1]"

    contents = {"what is x": "Definition and history of the thing called X in engineering.",
                "why x": "Economic benefits and market adoption drivers behind rapid growth."}

    def fake_search(query, max_results=None):
        return [{"title": f"Src {query}", "url": f"https://ex.com/{query.replace(' ', '-')}",
                 "content": contents[query]}]

    monkeypatch.setattr(llm, "chat_json", fake_json)
    monkeypatch.setattr(llm, "chat", fake_chat)
    monkeypatch.setattr(search, "web_search", fake_search)

    from app.graph import run_research
    steps = []
    state = run_research("job1", "X", 2, on_step=steps.append)

    assert steps == ["planner", "search", "dedupe", "summarize", "writer", "reviewer", "exporter"]
    assert state["review"]["approved"]
    assert (tmp_path / "job1" / "report.md").exists()
    assert (tmp_path / "job1" / "report.pdf").stat().st_size > 1000
    assert "## References" in state["report"]
