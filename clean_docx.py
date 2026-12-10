#!/usr/bin/env python3
"""
AERIS DOCX Cleaner & Standardizer

Standardizes every DOCX file to clean, ordinary Microsoft Word formatting:
- White page background
- Black text only
- Arial font, 11pt body / bold headings
- No colors, no shaded tables, no headers/footers, no decorative elements
- Simple tables with minimal formatting
"""
import glob
import os
from docx import Document
from docx.shared import Pt, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BLACK = RGBColor(0x00, 0x00, 0x00)
BODY_FONT = "Arial"
BODY_SIZE = Pt(11)
H1_SIZE = Pt(13)
H2_SIZE = Pt(12)

DOCX_ROOT = "docs/AERIS_COMPLETE_DOCUMENTATION"


def set_cell_background(cell, fill=None):
    """Remove or set table cell shading. fill=None removes shading (white)."""
    tcPr = cell._tc.get_or_add_tcPr()
    # Remove existing shd
    for shd in tcPr.findall(qn('w:shd')):
        tcPr.remove(shd)
    if fill is not None:
        shd = OxmlElement('w:shd')
        shd.set(qn('w:val'), 'clear')
        shd.set(qn('w:color'), 'auto')
        shd.set(qn('w:fill'), fill)
        tcPr.append(shd)


def clean_table(table):
    """Remove all cell shading and set simple table style."""
    # Remove table-level shading/borders color
    tbl = table._tbl
    tblPr = tbl.tblPr
    if tblPr is not None:
        for shd in tblPr.findall(qn('w:shd')):
            tblPr.remove(shd)
        # Set table style to a plain one (TableGrid equivalent)
        for style_elem in tblPr.findall(qn('w:tblStyle')):
            tblPr.remove(style_elem)
    for row in table.rows:
        for cell in row.cells:
            set_cell_background(cell, None)
            # Clean paragraph runs in cell
            for p in cell.paragraphs:
                clean_paragraph_runs(p)


def clean_paragraph_runs(paragraph):
    """Remove color and enforce black Arial on all runs in a paragraph."""
    for r in paragraph.runs:
        if r.font.color and r.font.color.rgb is not None:
            r.font.color.rgb = BLACK
        # Explicitly set black color
        r.font.color.rgb = BLACK
        # Font name: keep Arial for body; for headings we handle via styles
        if r.font.name is not None and r.font.name.lower() != "arial":
            # Don't override symbol fonts; only change standard text fonts
            if r.font.name.lower() not in ("times new roman", "times", "symbol", "wingdings"):
                r.font.name = BODY_FONT
        # Size: leave as-is unless it's extreme; body paragraphs should be 11pt
        # We'll enforce via paragraph style instead.


def clean_paragraph(paragraph):
    """Ensure paragraph uses black text and clean runs."""
    clean_paragraph_runs(paragraph)


def clean_section(section):
    """Remove header/footer content and set white page background."""
    # Clear header
    header = section.header
    header.is_linked_to_previous = False
    for p in list(header.paragraphs):
        p.text = ""
    # Clear footer
    footer = section.footer
    footer.is_linked_to_previous = False
    for p in list(footer.paragraphs):
        p.text = ""
    # Page background: ensure white (no color)
    # docx doesn't directly expose page color; we manipulate sectPr
    sectPr = section._sectPr
    # Remove existing bgColor / background
    for bg in sectPr.findall(qn('w:bgColor')):
        sectPr.remove(bg)
    for bg in sectPr.findall(qn('w:background')):
        sectPr.remove(bg)
    # Add white page background explicitly
    bg = OxmlElement('w:background')
    bg.set(qn('w:color'), 'FFFFFF')
    bg.set(qn('w:themeFill'), 'background1')
    bg.set(qn('w:fill'), 'FFFFFF')
    sectPr.append(bg)


def standardize_docx(path):
    """Open, standardize, and save a DOCX file."""
    doc = Document(path)

    # --- Styles ---
    styles = doc.styles

    # Normal style
    normal = styles['Normal']
    normal.font.name = BODY_FONT
    normal.font.size = BODY_SIZE
    normal.font.color.rgb = BLACK
    normal.font.bold = False
    normal.font.italic = False
    # Set East Asian font too
    rPr = normal.element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts')
        rPr.append(rFonts)
    rFonts.set(qn('w:ascii'), BODY_FONT)
    rFonts.set(qn('w:hAnsi'), BODY_FONT)
    rFonts.set(qn('w:cs'), BODY_FONT)

    # Heading 1
    h1 = styles['Heading 1']
    h1.font.name = BODY_FONT
    h1.font.size = H1_SIZE
    h1.font.bold = True
    h1.font.italic = False
    h1.font.color.rgb = BLACK
    rPr = h1.element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts')
        rPr.append(rFonts)
    rFonts.set(qn('w:ascii'), BODY_FONT)
    rFonts.set(qn('w:hAnsi'), BODY_FONT)
    rFonts.set(qn('w:cs'), BODY_FONT)

    # Heading 2
    h2 = styles['Heading 2']
    h2.font.name = BODY_FONT
    h2.font.size = H2_SIZE
    h2.font.bold = True
    h2.font.italic = False
    h2.font.color.rgb = BLACK
    rPr = h2.element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts')
        rPr.append(rFonts)
    rFonts.set(qn('w:ascii'), BODY_FONT)
    rFonts.set(qn('w:hAnsi'), BODY_FONT)
    rFonts.set(qn('w:cs'), BODY_FONT)

    # --- Paragraphs ---
    for p in doc.paragraphs:
        clean_paragraph(p)

    # --- Tables ---
    for t in doc.tables:
        clean_table(t)

    # --- Sections (headers/footers/background) ---
    for section in doc.sections:
        clean_section(section)

    doc.save(path)
    return True


if __name__ == "__main__":
    files = sorted(glob.glob(os.path.join(DOCX_ROOT, "**", "*.docx"), recursive=True))
    print(f"Found {len(files)} DOCX files")
    for f in files:
        try:
            standardize_docx(f)
            print(f"  OK: {f}")
        except Exception as e:
            print(f"  FAIL: {f} -> {e}")
    print("Done.")
