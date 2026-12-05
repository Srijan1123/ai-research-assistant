
import json
import re

from app import llm

SYSTEM = (
    "You are a professional report writer. "
    "Write clear, well-structured, neutral prose."
)

CITATION_PATTERN = re.compile(r"\[(\d+)\]")


def _body(report: str) -> str:
    return report.split("\n## References")[0].rstrip()


def _cited_source_ids(report: str) -> set[int]:
    body = _body(report)
    return {
        int(source_id)
        for source_id in CITATION_PATTERN.findall(body)
    }


def writer_node(state: dict) -> dict:
    findings = "\n\n".join(
        f"### {task['question']}\n{state['findings'][task['id']]}"
        for task in state["plan"]
    )

    sources = "\n".join(
        f"[{source['id']}] {source['title']} ({source['url']})"
        for source in state["sources"]
    )

    prompt = f"""Write a professional research report in Markdown on: {state['topic']}

Objective: {state['objective']}

Structure: one '# <title>' line, then exactly these sections:
## Executive Summary
## Key Findings
## Detailed Analysis
## Conclusion

Do NOT write a References section.

Rules:
- Use only the findings and evidence provided below.
- Cite every factual claim inline using [n].
- Use only source numbers listed below.
- Place citations immediately after the claims they support.
- Do not invent facts, statistics, quotations, or sources.
- Avoid unsupported generalizations.

FINDINGS:
{findings}

AVAILABLE SOURCES:
{sources}"""

    review = state.get("review")

    if review and state.get("report"):
        prompt += (
            "\n\nREVISE the previous draft to address every reviewer issue. "
            "Do not remove valid citations or introduce unsupported claims.\n"
            f"REVIEW FEEDBACK:\n{json.dumps(review.get('issues', []))}"
            f"\n\nPREVIOUS DRAFT:\n{_body(state['report'])}"
        )

    body = _body(
        llm.chat(SYSTEM, prompt, temperature=0.3)
    )

    # Only include sources actually cited in the generated report.
    cited_ids = _cited_source_ids(body)

    references = [
        f"- **[{source['id']}]** "
        f"[{source['title']}]({source['url']})"
        for source in state["sources"]
        if int(source["id"]) in cited_ids
    ]

    reference_section = "\n".join(references)

    report = (
        f"{body}\n\n## References\n\n"
        f"{reference_section}\n"
    )

    return {
        "report": report,
        "revisions": (
            state.get("revisions", 0) + (1 if review else 0)
        ),
    }
