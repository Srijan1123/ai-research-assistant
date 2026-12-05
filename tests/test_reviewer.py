from app import llm
from app.agents.reviewer import reviewer_node

def make_state(report, sources):
    return {
        "topic": "Artificial Intelligence",
        "objective": "Evaluate AI applications",
        "report": report,
        "sources": sources,
    }

def make_report(executive, findings, analysis, conclusion):
    return f"""# AI Research Report

## Executive Summary
{executive}

## Key Findings
{findings}

## Detailed Analysis
{analysis}

## Conclusion
{conclusion}

## References
"""

def test_reviewer_approves_valid_citations(monkeypatch):
    monkeypatch.setattr(
        llm,
        "chat_json",
        lambda system, user: {
            "approved": True,
            "score": 9,
            "issues": [],
        },
    )

    report = make_report(
        "Artificial intelligence supports healthcare [1].",
        "AI improves diagnostic workflows [1].",
        "Research identifies several practical applications [1].",
        "AI has significant potential [1].",
    )

    state = make_state(
        report,
        [
            {
                "id": 1,
                "title": "AI in Healthcare",
                "url": "https://example.com/healthcare",
                "content": "Research about artificial intelligence in healthcare.",
            },
            {
                "id": 2,
                "title": "Unused Source",
                "url": "https://example.com/unused",
                "content": "An unrelated source.",
            },
        ],
    )

    result = reviewer_node(state)["review"]

    assert result["approved"] is True
    assert result["citation_coverage"] == 1.0
    assert result["cited_sources"] == [1]
    assert result["uncited_sources"] == [2]

def test_reviewer_rejects_invalid_citations(monkeypatch):
    monkeypatch.setattr(
        llm,
        "chat_json",
        lambda system, user: {
            "approved": True,
            "score": 10,
            "issues": [],
        },
    )

    report = make_report(
        "Artificial intelligence supports healthcare [99].",
        "AI improves diagnostic workflows [99].",
        "Research identifies several practical applications [99].",
        "AI has significant potential [99].",
    )

    state = make_state(
        report,
        [
            {
                "id": 1,
                "title": "AI in Healthcare",
                "url": "https://example.com/healthcare",
                "content": "Research about artificial intelligence.",
            }
        ],
    )

    result = reviewer_node(state)["review"]

    assert result["approved"] is False
    assert result["invalid_citations"] == [99]

def test_reviewer_rejects_uncited_claims(monkeypatch):
    monkeypatch.setattr(
        llm,
        "chat_json",
        lambda system, user: {
            "approved": True,
            "score": 10,
            "issues": [],
        },
    )

    report = make_report(
        "Artificial intelligence supports healthcare [1].",
        "AI improves diagnostic workflows [1].",
        "Research identifies several practical applications [1]. "
        "AI reduces every healthcare cost.",
        "AI has significant potential [1].",
    )

    state = make_state(
        report,
        [
            {
                "id": 1,
                "title": "AI in Healthcare",
                "url": "https://example.com/healthcare",
                "content": "Research about artificial intelligence.",
            }
        ],
    )

    result = reviewer_node(state)["review"]

    assert result["approved"] is False
    assert result["uncited_claims"] == 1
    assert result["citation_coverage"] < 1.0

def test_reviewer_sends_source_evidence_to_llm(monkeypatch):
    captured = {}

    def fake_chat_json(system, user):
        captured["prompt"] = user
        return {
            "approved": True,
            "score": 9,
            "issues": [],
        }

    monkeypatch.setattr(llm, "chat_json", fake_chat_json)

    report = make_report(
        "Artificial intelligence supports healthcare [1].",
        "AI improves diagnostic workflows [1].",
        "Research identifies several practical applications [1].",
        "AI has significant potential [1].",
    )

    state = make_state(
        report,
        [
            {
                "id": 1,
                "title": "AI in Healthcare",
                "url": "https://example.com/healthcare",
                "content": "Unique evidence text for reviewer testing.",
            }
        ],
    )

    reviewer_node(state)

    assert "Unique evidence text for reviewer testing." in captured["prompt"]
    assert "Do not assume that a citation supports a claim" in captured["prompt"]
