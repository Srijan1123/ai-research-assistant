from pathlib import Path

import markdown
from fpdf import FPDF

_MAP = {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-",
        "\u2014": "-", "\u2022": "-", "\u2026": "...", "\u00a0": " "}


def _latin1(text: str) -> str:
    for k, v in _MAP.items():
        text = text.replace(k, v)
    return text.encode("latin-1", "replace").decode("latin-1")


def markdown_to_pdf(md_text: str, path: Path, title: str = "Research Report") -> None:
    html = markdown.markdown(_latin1(md_text), extensions=["sane_lists"])
    pdf = FPDF()
    pdf.set_title(_latin1(title))
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    pdf.write_html(html)
    pdf.output(str(path))
