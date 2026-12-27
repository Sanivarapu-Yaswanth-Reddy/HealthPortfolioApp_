"""Builds the Healthify source code listing as a Word file, in the same style as the project report. It starts with the index: no cover, no introduction.

The code is printed compactly and continuously, with a folder tree as index, by dev/code_listing.py. config.py is left out
because it holds the real database password and keys; demo passwords are masked.

    python dev/build_source_code.py <output .docx>

Then dev/finish_project_report.ps1 <output .docx> fills in the index and saves the PDF.
"""
import os
import re
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import code_listing as CL  # noqa: E402

OUT = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(HERE, "..", "HealthPortfolio")
LOGO = os.path.join(HERE, "report_assets", "dps_logo.png")

RED = RGBColor(0xC0, 0x00, 0x00)
BLUE = RGBColor(0x1F, 0x6F, 0xC1)
GREEN = RGBColor(0x0B, 0x73, 0x6B)
INK = RGBColor(0x1E, 0x1E, 0x22)
GREY = RGBColor(0x59, 0x59, 0x60)
FONT, MONO = "Arial", "Consolas"
YEAR = "2026-27"
TITLE = "HEALTHIFY: A PERSONAL HEALTH RECORD FOR FAMILIES AND DOCTORS"
STUDENTS = [("S. Yaswanth Reddy", "27"), ("V. Chandrahas Varma", "32")]
CLASS_SECTION = "XII - B"
FIRST_PAGE = 38

doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.top_margin = sec.bottom_margin = Cm(2.3)
sec.left_margin = sec.right_margin = Cm(2.3)
sec.footer_distance = Cm(1.2)


def page_border(section):
    b = OxmlElement("w:pgBorders")
    b.set(qn("w:offsetFrom"), "page")
    for side in ("top", "left", "bottom", "right"):
        e = OxmlElement(f"w:{side}")
        for k, v in (("val", "single"), ("sz", "12"), ("space", "24"), ("color", "000000")):
            e.set(qn(f"w:{k}"), v)
        b.append(e)
    section._sectPr.append(b)


def add_field(run, code):
    for kind, text in (("begin", None), ("instr", code), ("separate", None), ("text", "1"), ("end", None)):
        if kind in ("begin", "separate", "end"):
            f = OxmlElement("w:fldChar")
            f.set(qn("w:fldCharType"), kind)
            run._r.append(f)
        else:
            t = OxmlElement("w:instrText" if kind == "instr" else "w:t")
            t.set(qn("xml:space"), "preserve")
            t.text = text
            run._r.append(t)


page_border(sec)
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run()
r.font.name, r.font.size = FONT, Pt(10)
add_field(r, "PAGE")

st = doc.styles["Normal"]
st.font.name, st.font.size, st.font.color.rgb = FONT, Pt(11), INK
st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
st.paragraph_format.space_after = Pt(6)
st.paragraph_format.line_spacing = 1.2


def set_font(style, name):
    rpr = style.element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.append(fonts)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        fonts.set(qn(a), name)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if fonts.get(qn(a)) is not None:
            del fonts.attrib[qn(a)]


for name, size, color in (("Heading 1", 20, RED), ("Heading 2", 13, BLUE)):
    h = doc.styles[name]
    h.font.name, h.font.size, h.font.bold, h.font.color.rgb, h.font.italic = FONT, Pt(size), True, color, False
    set_font(h, FONT)
    h.paragraph_format.space_before = Pt(0 if name == "Heading 1" else 16)
    h.paragraph_format.space_after = Pt(8 if name == "Heading 1" else 2)
    h.paragraph_format.keep_with_next = True
doc.styles["Heading 1"].paragraph_format.page_break_before = True

CL.add_styles(doc)


def runs(p, text, size=None, color=None, italic=False):
    for i, part in enumerate(re.split(r"\*\*", text)):
        if part:
            r = p.add_run(part)
            r.bold, r.italic = i % 2 == 1, italic
            if size:
                r.font.size = Pt(size)
            if color:
                r.font.color.rgb = color
    return p


def P(text, align="justify", **kw):
    p = doc.add_paragraph()
    p.alignment = {"justify": WD_ALIGN_PARAGRAPH.JUSTIFY, "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "left": WD_ALIGN_PARAGRAPH.LEFT}[align]
    return runs(p, text, **kw)


def gap(n=1):
    for _ in range(n):
        doc.add_paragraph().paragraph_format.space_after = Pt(0)


# ================================================================== index
tree = CL.load()
n_files, n_lines = CL.stats(tree)
P("INDEX", "left", size=16, color=RED).runs[0].bold = True
CL.print_index(doc, add_field, tree)

# ================================================================== the code
CL.print_code(doc, tree)

# the pages follow on from the report's; later sections simply continue
start = OxmlElement("w:pgNumType")
start.set(qn("w:start"), str(FIRST_PAGE))
first = doc.sections[0]._sectPr
first.find(qn("w:cols")).addprevious(start) if first.find(qn("w:cols")) is not None else first.append(start)

doc.save(OUT)
print("saved", OUT, "files:", n_files, "lines:", sum(n_lines.values()))
