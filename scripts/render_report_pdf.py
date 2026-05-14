#!/usr/bin/env python3
from __future__ import annotations

import argparse
import html
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase import pdfmetrics
from reportlab.platypus import Paragraph, Preformatted, SimpleDocTemplate, Spacer


def register_fonts() -> None:
    # Use built-in CID font for CJK rendering.
    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))


def build_styles():
    base = getSampleStyleSheet()
    normal = ParagraphStyle(
        "NormalCJK",
        parent=base["Normal"],
        fontName="STSong-Light",
        fontSize=10.5,
        leading=15,
        spaceAfter=4,
    )
    h1 = ParagraphStyle(
        "H1CJK",
        parent=base["Heading1"],
        fontName="STSong-Light",
        fontSize=19,
        leading=24,
        textColor=colors.HexColor("#1f2d3d"),
        spaceBefore=6,
        spaceAfter=8,
    )
    h2 = ParagraphStyle(
        "H2CJK",
        parent=base["Heading2"],
        fontName="STSong-Light",
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#1f2d3d"),
        spaceBefore=8,
        spaceAfter=5,
    )
    h3 = ParagraphStyle(
        "H3CJK",
        parent=base["Heading3"],
        fontName="STSong-Light",
        fontSize=11.5,
        leading=15,
        textColor=colors.HexColor("#34495e"),
        spaceBefore=6,
        spaceAfter=4,
    )
    meta = ParagraphStyle(
        "Meta",
        parent=normal,
        textColor=colors.HexColor("#5c6b7a"),
    )
    code = ParagraphStyle(
        "Code",
        parent=normal,
        fontName="STSong-Light",
        fontSize=9.4,
        leading=13,
        leftIndent=6,
    )
    return h1, h2, h3, normal, meta, code


def markdown_to_story(md_text: str):
    h1, h2, h3, normal, meta, code = build_styles()
    story = []
    in_code_block = False
    code_lines: list[str] = []

    for raw_line in md_text.splitlines():
        line = raw_line.rstrip("\n")

        if line.strip().startswith("```"):
            if in_code_block:
                story.append(Preformatted("\n".join(code_lines), code))
                story.append(Spacer(1, 2 * mm))
                code_lines.clear()
                in_code_block = False
            else:
                in_code_block = True
            continue

        if in_code_block:
            code_lines.append(line)
            continue

        if not line.strip():
            story.append(Spacer(1, 1.2 * mm))
            continue

        escaped = html.escape(line)

        if line.startswith("# "):
            story.append(Paragraph(escaped[2:].strip(), h1))
            continue
        if line.startswith("## "):
            story.append(Paragraph(escaped[3:].strip(), h2))
            continue
        if line.startswith("### "):
            story.append(Paragraph(escaped[4:].strip(), h3))
            continue
        if line.startswith(">"):
            story.append(Paragraph(escaped[1:].strip(), meta))
            continue
        if line.lstrip().startswith("- "):
            bullet = line.lstrip()[2:].strip()
            story.append(Paragraph(f"• {html.escape(bullet)}", normal))
            continue
        if "|" in line and line.count("|") >= 2:
            # Keep markdown table rows monospace-like for robust rendering.
            story.append(Preformatted(line, code))
            continue

        story.append(Paragraph(escaped, normal))

    if code_lines:
        story.append(Preformatted("\n".join(code_lines), code))

    return story


def render(md_path: Path, pdf_path: Path) -> None:
    register_fonts()
    md_text = md_path.read_text(encoding="utf-8")
    story = markdown_to_story(md_text)
    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=14 * mm,
        title=md_path.stem,
        author="XvirMind",
    )
    doc.build(story)


def main():
    parser = argparse.ArgumentParser(description="Render markdown report to PDF")
    parser.add_argument("input_md", type=Path)
    parser.add_argument("output_pdf", type=Path)
    args = parser.parse_args()
    render(args.input_md, args.output_pdf)


if __name__ == "__main__":
    main()
