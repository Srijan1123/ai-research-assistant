
import re

from app import config, llm

SYSTEM = (
    "You are a strict research report reviewer. Evaluate completeness, "
    "readability, logical flow, factual accuracy, and citation quality. "
    "Check whether each cited source actually supports the associated claim. "
    "Do not approve unsupported claims, fabricated facts, or misleading citations."
)

REQUIRED = [
    "Executive Summary",
    "Key Findings",
    "Detailed Analysis",
    "Conclusion",
]

CITATION_PATTERN = re.compile(r"\[(\d+)\]")
SENTENCE_PATTERN = re.compile(r"(?<=[.!?])\s+")

def _report_body(report: str) -> str:
    return report.split("\n## References")[0].rstrip()

def _extract_claims(body: str) -> list[str]:
    """Extract substantive report sentences for citation checks."""
    claims = []

    for line in body.splitlines():
        line = line.strip()

        if not line or line.startswith("#"):
            continue

        if re.fullmatch(r"[-|:\s]+", line):
            continue

        # Remove common Markdown list markers.
        line = re.sub(r"^[-*+]\s+", "", line)
        line = re.sub(r"^\d+[.)]\s+", "", line)

        for sentence in SENTENCE_PATTERN.split(line):
            sentence = sentence.strip()

            # Ignore fragments that contain fewer than two words.
            words = re.findall(r"\b[\w'-]+\b", sentence)

            if len(words) >= 2:
                claims.append(sentence)

    return claims

def reviewer_node(state: dict) -> dict:
    body = _report_body(state["report"])
    sources = state.get("sources", [])

    source_map = {
        int(source["id"]): source
        for source in sources
    }

    valid_ids = set(source_map)

    # Extract citations from the report.
    cited_ids = {
        int(source_id)
        for source_id in CITATION_PATTERN.findall(body)
    }

    invalid = sorted(cited_ids - valid_ids)
    used = cited_ids & valid_ids
    uncited_sources = sorted(valid_ids - cited_ids)

    # Check report structure and content.
    missing = []

    for heading in REQUIRED:
        match = re.search(
            rf"^##\s+{re.escape(heading)}\s*$",
            body,
            flags=re.MULTILINE,
        )

        if not match:
            missing.append(heading)
            continue

        section_start = match.end()
        next_section = re.search(
            r"^##\s+",
            body[section_start:],
            flags=re.MULTILINE,
        )

        section_end = (
            section_start + next_section.start()
            if next_section
            else len(body)
        )

        if not body[section_start:section_end].strip():
            missing.append(f"{heading} (empty)")

    # Check citation coverage at claim level.
    claims = _extract_claims(body)

    uncited_claims = [
        claim
        for claim in claims
        if not CITATION_PATTERN.search(claim)
    ]

    claim_coverage = (
        (len(claims) - len(uncited_claims)) / len(claims)
        if claims
        else 0.0
    )

    issues = []

    if invalid:
        issues.append(f"Invalid source citations: {invalid}")

    if missing:
        issues.append(f"Missing or empty required sections: {missing}")

    if uncited_claims:
        issues.append(
            f"{len(uncited_claims)} factual sentence(s) lack inline citations. "
            f"Examples: {uncited_claims[:5]}"
        )

    if not claims:
        issues.append("The report contains no substantive claims to review.")

    # Give Gemini the actual evidence behind cited claims.
    evidence = []

    for source_id in sorted(used):
        source = source_map[source_id]

        evidence.append(
            f"[{source_id}] {source.get('title', 'Untitled source')}\n"
            f"URL: {source.get('url', 'Unavailable')}\n"
            f"Content: {source.get('content', '')[:2500]}"
        )

    evidence_text = (
        "\n\n".join(evidence)
        if evidence
        else "No valid cited source evidence is available."
    )

    review_prompt = f"""Review this research report carefully.

REPORT:
{body}

AVAILABLE SOURCE EVIDENCE:
{evidence_text}

Evaluate:
1. Whether factual claims are supported by their cited sources.
2. Whether citations are relevant and placed appropriately.
3. Whether the report contains unsupported or contradictory claims.
4. Whether the analysis answers the research objective.
5. Whether the writing is clear, complete, and logically structured.

Do not assume that a citation supports a claim merely because its number is valid.

Return JSON only, using this structure:
{{
  "approved": true,
  "score": 8,
  "issues": ["Specific actionable issue"]
}}

Approve only when the report is factually responsible, sufficiently supported,
well structured, and readable. If you identify unsupported claims, explain them
in the issues list. The score must be an integer from 1 to 10."""

    data = llm.chat_json(SYSTEM, review_prompt)

    # Validate the AI review response.
    ai_approved = data.get("approved") is True

    try:
        score = max(1, min(10, int(data.get("score", 1))))
    except (TypeError, ValueError):
        score = 1

    ai_issues = data.get("issues", [])

    if not isinstance(ai_issues, list):
        ai_issues = ["Reviewer returned an invalid issues format."]

    issues.extend(str(issue) for issue in ai_issues)

    # Final approval requires both semantic and deterministic checks.
    approved = (
        ai_approved
        and not invalid
        and not missing
        and not uncited_claims
        and bool(claims)
    )

    return {
        "review": {
            "approved": approved,
            "score": score,
            "issues": issues,
            "citation_coverage": round(claim_coverage, 2),
            "total_claims": len(claims),
            "uncited_claims": len(uncited_claims),
            "cited_sources": sorted(used),
            "uncited_sources": uncited_sources,
            "invalid_citations": invalid,
        }
    }

def route_after_review(state: dict) -> str:
    if (
        not state["review"]["approved"]
        and state.get("revisions", 0) < config.MAX_REVISIONS
    ):
        return "revise"

    return "finish"