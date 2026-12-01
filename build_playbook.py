"""Assemble playbook_source (front + 12 chapters + back) with diagrams into playbook.md and a self-contained playbook.html.
Run: uv run python build_playbook.py"""
import re
from pathlib import Path

import markdown

import sys

BOOK = sys.argv[1] if len(sys.argv) > 1 else "groww"
BOOKS = {
    "groww": dict(folder="Backtested by Groww", title="The Backtested Playbook", chapters=12,
                  sub="12 tested trading strategies for Nifty options and futures, with rules, worked examples, diagrams and practice drills",
                  src="Built from the Backtested by Groww series"),
    "minervini": dict(folder="Mark Minervini", title="The Minervini Playbook", chapters=12,
                      sub="Trading growth-stock breakouts the SEPA way: screen, setup, risk, sizing and selling, with rules, worked examples, diagrams and practice drills",
                      src="Built from Mark Minervini's books and webinars (performance figures are self-reported)"),
}
CFG = BOOKS[BOOK]
TITLE = CFG["title"]
ROOT = Path(__file__).parent / "output" / CFG["folder"]
V3 = ROOT / "playbook_source"
DIAGRAMS_MINERVINI = {
    2: [("d02_stage_cycle.svg", "Figure: the four stages; only buy Stage 2")],
    4: [("d04_vcp.svg", "Figure: shrinking pullbacks with volume drying up, then a breakout")],
    7: [("d07_exposure_ramp.svg", "Figure: build exposure only as trades work")],
    8: [("d06_stop_ladder.svg", "Figure: the stop ladder from entry to trail")],
}
DIAGRAMS = {  # chapter number -> (file, caption) shown just before "The rules"
    1: [("d01_strike_returns.svg", "Figure: how strike choice pays off as the Nifty move gets bigger")],
    2: [("d02_orb_paths.svg", "Figure: the three opening-range entries"),
        ("d02b_orb_points.svg", "Figure: longer opening ranges did better for plain breakouts")],
    3: [("d03_vwap_flow.svg", "Figure: the VWAP opening continuation at a glance")],
    4: [("d04_ema_stop_and_reverse.svg", "Figure: always in a trade, flipping on each crossover")],
    5: [("d05_option_selling_payoffs.svg", "Figure: the shape of profit for each structure")],
    6: [("d06_oi_levels.svg", "Figure: trading the break of the open-interest level")],
    8: [("d08_gap_fade_follow.svg", "Figure: which way to trade each gap size")],
    10: [("d04_ema_stop_and_reverse.svg", "Figure: the stop-and-reverse idea (here with EMAs)")],
    11: [("d11_tail_put_hedge.svg", "Figure: how a small put allocation cushions a crash")],
}


if BOOK == "minervini":
    DIAGRAMS = DIAGRAMS_MINERVINI


def img(name: str, cap: str) -> str:
    return f"![{cap}](diagrams/{name})\n\n*{cap}*\n\n"


def chapter(n: int) -> str:
    text = (V3 / f"ch{n:02d}.md").read_text(encoding="utf-8")
    figs = "".join(img(*d) for d in DIAGRAMS.get(n, []))
    if not figs:
        return text
    m = re.search(r"^\*\*The rules", text, re.M)
    return text[:m.start()] + figs + text[m.start():] if m else text + "\n\n" + figs


front = (V3 / "front.md").read_text(encoding="utf-8")
marker = "## Which strategy for which situation"  # Minervini front.md already embeds its figure
if "d00_which_strategy" not in front:
    front = front.replace(marker, marker + "\n\n" + img("d00_which_strategy.svg", "Figure: which strategy to open first"), 1)
(V3 / "front.md").write_text(front, encoding="utf-8")

md = front + "".join("\n\n" + chapter(n) for n in range(1, CFG["chapters"] + 1)) + "\n" + (V3 / "back.md").read_text(encoding="utf-8")
(V3 / "playbook.md").write_text(md, encoding="utf-8")

cover = (f'<div class="cover"><h1>{TITLE}</h1><p class="sub">{CFG["sub"]}</p><p class="src">{CFG["src"]}</p></div>')
NL = chr(10)
body = md.replace(f"# {TITLE}", "**Contents**" + NL * 2 + "[TOC]" + NL, 1)
html = markdown.markdown(body, extensions=["tables", "toc"], extension_configs={"toc": {"toc_depth": "2"}})
html = re.sub(r'<img alt="[^"]*" src="diagrams/([^"]+)" ?/?>',
              lambda m: (V3 / "diagrams" / m.group(1)).read_text(encoding="utf-8"), html)
css = ("body{font-family:Georgia,'Segoe UI',serif;max-width:820px;margin:2rem auto;padding:0 1rem;line-height:1.6;color:#1f2937}"
       "h1,h2,h3{font-family:'Segoe UI',Arial,sans-serif}h2{margin-top:3rem;border-bottom:2px solid #e5e7eb;padding-bottom:.3rem}"
       "table{border-collapse:collapse;margin:1rem 0;font-size:.92rem}td,th{border:1px solid #d1d5db;padding:.35rem .6rem;text-align:left}"
       "th{background:#f3f4f6}svg{max-width:100%;height:auto;display:block;margin:1rem auto}"
       "@page{size:A4;margin:18mm 16mm;@bottom-center{content:counter(page);font:9pt Arial;color:#6b7280}}"
       "@page:first{@bottom-center{content:none}}"
       ".cover{text-align:center;padding:60mm 0 30mm;page-break-after:always}.cover h1{font-size:2.8rem;margin-bottom:.5rem}"
       ".cover .sub{font-size:1.15rem;color:#374151}.cover .src{color:#6b7280;margin-top:3rem}"
       ".toc{page-break-after:always}.toc ul{list-style:none;padding-left:1rem}.toc>ul{padding-left:0}"
       "h2{page-break-before:always}h2.toc-h{page-break-before:auto}"
       "table,svg,img{page-break-inside:avoid}p,li{orphans:3;widows:3}"
       "@media print{body{max-width:none;margin:0;padding:0;font-size:11pt}svg{max-height:95mm}}")
(V3 / "playbook.html").write_text(
    f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{TITLE}</title>'
    f"<style>{css}</style></head><body>{cover}{html}</body></html>", encoding="utf-8")

import subprocess  # print to PDF with Edge (headless), no extra installs
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
pdf = ROOT / f"{TITLE}.pdf"
subprocess.run([EDGE, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf}",
                (V3 / "playbook.html").as_uri()], check=True, timeout=180)
print("PDF:", pdf, pdf.stat().st_size // 1024, "KB")
print(len(md.split()), "words;", html.count("<svg"), "diagrams inline")

import build_docx
build_docx.use(ROOT)
build_docx.build(ROOT / f"{TITLE}.docx", TITLE, CFG["sub"])
print("DOCX written")
