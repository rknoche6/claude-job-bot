"""Render a resume markdown file to a one-page PDF in the layout of Ryan's improved resume
(ethanevans.com/resumes): blue name and title, blue section headings over a black rule,
role | company with right-aligned dates, scope bullet with sub-bullets, skills in 3 columns.

Usage: render_resume.py in.md out.pdf [scale]

Markdown conventions:
  # Name                         -> large blue name
  title: Text                    -> blue title under the name
  contact: a | b | c             -> contact line (repeatable)
  ## Section                     -> blue heading + rule
  ### Role | Company || Dates    -> bold italic role, company, dates on the right
  ### **Org** || Right text      -> bold org line (education), right text on the right
  > text                         -> italic line under a role
  - text / "  - text"            -> bullet / sub-bullet; **bold** marks the result
  - items under "## Skills"      -> 3-column grid
  other text                     -> paragraph (Summary)
"""
import re
import sys

from reportlab.lib.colors import HexColor, black
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import NAME  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
K = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
FONT, BOLD, ITAL, BOLDITAL = "Helvetica", "Helvetica-Bold", "Helvetica-Oblique", "Helvetica-BoldOblique"
BLUE = HexColor("#2E5C8A")
LEFT, RIGHT = 15 * mm, 15 * mm
WIDTH = A4[0] - LEFT - RIGHT

base = ParagraphStyle("base", fontName=FONT, fontSize=9.6 * K, leading=12.4 * K)
name = ParagraphStyle("name", fontName=BOLD, fontSize=21, leading=24, textColor=BLUE)
title = ParagraphStyle("title", parent=name, fontSize=15, leading=19, spaceAfter=2)
contact = ParagraphStyle("contact", parent=base, fontSize=9.2, leading=11.8)
heading = ParagraphStyle("heading", fontName=BOLD, fontSize=10.8 * K, leading=13 * K, textColor=BLUE,
                         spaceBefore=7 * K)
summary = ParagraphStyle("summary", parent=base, leftIndent=12 * mm, alignment=4)
role = ParagraphStyle("role", parent=base)
right = ParagraphStyle("right", parent=role, alignment=2)
subline = ParagraphStyle("subline", parent=base, fontName=ITAL, textColor=HexColor("#444444"))
b1 = ParagraphStyle("b1", parent=base, alignment=4, leftIndent=8 * mm, bulletIndent=3.5 * mm,
                    spaceBefore=1 * K)
b2 = ParagraphStyle("b2", parent=base, alignment=4, leftIndent=14 * mm, bulletIndent=10 * mm,
                    spaceBefore=1.2 * K)
cell = ParagraphStyle("cell", parent=base, leftIndent=8 * mm, bulletIndent=3.5 * mm)


def inline(t):
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = t.replace("→", "›").replace("−", "-")  # not in WinAnsi
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*(.+?)\*(?![\w*])", r"<i>\1</i>", t)
    return t


def two_col(left_html, right_html):
    t = Table([[Paragraph(left_html, role), Paragraph(right_html, right)]],
              colWidths=[WIDTH * 0.75, WIDTH * 0.25])
    t.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                           ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                           ("VALIGN", (0, 0), (-1, -1), "BOTTOM")]))
    return t


story, section, skills, para = [], "", [], []


def flush():
    if para:
        story.append(Paragraph(" ".join(inline(p) for p in para), summary if section == "SUMMARY" else base))
        para.clear()
    if skills:
        rows = [skills[i:i + 3] + [""] * (3 - len(skills[i:i + 3])) for i in range(0, len(skills), 3)]
        grid = [[Paragraph(inline(c), cell, bulletText="•" if c else None) for c in r] for r in rows]
        t = Table(grid, colWidths=[WIDTH / 3] * 3)
        t.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                               ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0.5), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        story.append(t)
        skills.clear()


for line in open(src, encoding="utf-8").read().splitlines():
    s = line.strip()
    if line.startswith("# "):
        story.append(Paragraph(inline(line[2:]).upper(), name))
    elif s.startswith("title:"):
        story.append(Paragraph(inline(s[6:].strip()).upper(), title))
    elif s.startswith("contact:"):
        story.append(Paragraph(inline(s[8:].strip()).replace(" | ", " <b>|</b> "), contact))
    elif line.startswith("## "):
        flush()
        section = line[3:].strip().upper()
        story.append(Paragraph(section, heading))
        story.append(HRFlowable(width="100%", thickness=1.3, color=black, spaceBefore=1, spaceAfter=2.5 * K))
    elif line.startswith("### "):
        flush()
        left, _, dates = line[4:].partition("||")
        left = left.strip()
        if " | " in left and not left.startswith("**"):
            r, _, org = left.partition(" | ")
            left_html = f"<font name='{BOLDITAL}'>{inline(r)}</font> <b>|</b> {inline(org)}"
        else:
            left_html = inline(left)
        if story and not isinstance(story[-1], HRFlowable):
            story.append(Spacer(1, 4 * K))
        story.append(two_col(left_html, inline(dates.strip())))
    elif s.startswith("> "):
        flush()
        story.append(Paragraph(inline(s[2:]), subline))
    elif s.startswith("- ") and section == "SKILLS":
        skills.append(s[2:])
    elif line.startswith("  - "):
        flush()
        story.append(Paragraph(inline(s[2:]), b2, bulletText="o"))
    elif line.startswith("- "):
        flush()
        story.append(Paragraph(inline(s[2:]), b1, bulletText="•"))
    elif not s:
        flush()
    else:
        para.append(s)
flush()

SimpleDocTemplate(out, pagesize=A4, leftMargin=LEFT, rightMargin=RIGHT, topMargin=11 * mm, bottomMargin=10 * mm,
                  title=f"{NAME} - Resume", author=NAME).build(story)
