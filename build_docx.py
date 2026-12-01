"""Convert playbook_source/playbook.md to an editable Word file with diagrams (PNG made by Edge) and page numbers.
Run by build_playbook.py, or: uv run python build_docx.py"""
import re
import subprocess
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).parent / "output" / "Backtested by Groww"
SRC = ROOT / "playbook_source"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
IMG = SRC / "diagrams_png"


def to_png(svg: Path) -> Path:
    IMG.mkdir(exist_ok=True)
    png = IMG / (svg.stem + ".png")
    m = re.search(r'viewBox="0 0 (\d+) (\d+)"', svg.read_text(encoding="utf-8"))
    w, h = (int(m.group(1)), int(m.group(2))) if m else (640, 300)
    subprocess.run([EDGE, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                    f"--window-size={w},{h}", f"--screenshot={png}", svg.as_uri()], check=True, timeout=60)
    return png


def runs(par, text, size=None):
    text = text.replace("`", "")
    for part in re.split(r"(\*\*.+?\*\*|\*[^*\s][^*]*?\*)", text):
        if not part:
            continue
        bold, ital = part.startswith("**") and part.endswith("**") and len(part) > 4, False
        if not bold and part.startswith("*") and part.endswith("*") and len(part) > 2:
            ital = True
        r = par.add_run(part[2:-2] if bold else part[1:-1] if ital else part)
        r.bold, r.italic = bold or None, ital or None
        if size:
            r.font.size = Pt(size)


def page_number_footer(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    for kind, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        if kind:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = txt
        r._r.append(el)
    r.font.size, r.font.color.rgb = Pt(9), RGBColor(0x6B, 0x72, 0x80)


def use(root: Path) -> None:
    """Point the builder at another book folder (default: Backtested by Groww)."""
    global ROOT, SRC, IMG
    ROOT, SRC, IMG = root, root / "playbook_source", root / "playbook_source" / "diagrams_png"


def build(out: Path, title: str = "The Backtested Playbook",
          subtitle: str = "12 tested trading strategies for Nifty options and futures, with rules, worked examples, "
                          "diagrams and practice drills") -> None:
    lines = (SRC / "playbook.md").read_text(encoding="utf-8").splitlines()
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2)
    sec.top_margin = sec.bottom_margin = Cm(2)
    doc.styles["Normal"].font.name, doc.styles["Normal"].font.size = "Calibri", Pt(11)
    page_number_footer(sec)

    heads = [ln[3:].strip() for ln in lines if ln.startswith("## ")]
    for _ in range(6):
        doc.add_paragraph()
    t = doc.add_heading(title, 0)
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub = doc.add_paragraph(subtitle)
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_page_break()
    doc.add_heading("Contents", 1)
    for h in heads:
        doc.add_paragraph(h, style="List Paragraph")
    first_h2 = True
    i = 0
    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if not s or s.startswith("# ") or s == "---":
            i += 1
        elif s.startswith("## "):
            h = doc.add_heading(s[3:], 1)
            h.paragraph_format.page_break_before = True
            i += 1
        elif s.startswith("### "):
            doc.add_heading(s[4:], 2)
            i += 1
        elif s.startswith("!["):
            m = re.match(r"!\[.*?\]\((.+?)\)", s)
            png = to_png(SRC / m.group(1))
            doc.add_picture(str(png), width=Cm(15))
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            i += 1
        elif s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            tbl = doc.add_table(rows=len(rows), cols=len(rows[0]))
            tbl.style = "Table Grid"
            for r, row in enumerate(rows):
                for c, cell in enumerate(row[:len(rows[0])]):
                    par = tbl.cell(r, c).paragraphs[0]
                    runs(par, f"**{cell}**" if r == 0 and cell else cell, 9.5)
            doc.add_paragraph()
        elif re.match(r"\s*[-*] ", ln):
            indent = (len(ln) - len(ln.lstrip())) // 2
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.left_indent = Cm(0.63 + 0.6 * indent)
            runs(p, re.sub(r"^\s*[-*] ", "", ln))
            i += 1
        elif re.match(r"\s*\d+\. ", ln):
            indent = (len(ln) - len(ln.lstrip())) // 3
            num = re.match(r"\s*(\d+)\. ", ln).group(1)
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.8 + 0.6 * indent)
            p.paragraph_format.first_line_indent = Cm(-0.6)
            runs(p, f"{num}. " + re.sub(r"^\s*\d+\. ", "", ln))
            i += 1
        else:
            p = doc.add_paragraph()
            if s.startswith("*Figure") or s.startswith("*Note"):
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            runs(p, s)
            i += 1
    doc.save(out)


if __name__ == "__main__":
    build(ROOT / "The Backtested Playbook.docx")
    print("DOCX written")
