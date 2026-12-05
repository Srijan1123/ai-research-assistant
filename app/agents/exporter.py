import json
import re

from app import config
from app.tools.export import markdown_to_pdf


def exporter_node(state: dict) -> dict:
    out = config.OUTPUT_DIR / state["job_id"]
    out.mkdir(parents=True, exist_ok=True)

    md_path = out / "report.md"
    md_path.write_text(state["report"], encoding="utf-8")

    m = re.search(r"^#\s+(.+)$", state["report"], flags=re.M)
    title = m.group(1) if m else state["topic"]
    pdf_path = out / "report.pdf"
    markdown_to_pdf(state["report"], pdf_path, title)

    trace = {k: state.get(k) for k in ("topic", "objective", "plan", "sources", "findings", "review")}
    (out / "trace.json").write_text(json.dumps(trace, indent=2, default=str), encoding="utf-8")
    return {"files": {"md": str(md_path), "pdf": str(pdf_path)}}
