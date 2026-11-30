"""Assemble playbook_v3 (front + 12 chapters + back) with diagrams into playbook.md and a self-contained playbook.html.
Run: uv run python build_playbook.py"""
import re
from pathlib import Path

import markdown

V3 = Path(__file__).parent / "output" / "Backtested by Groww" / "playbook_v3"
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
marker = "## Which strategy for which situation"
if "d00_which_strategy" not in front:
    front = front.replace(marker, marker + "\n\n" + img("d00_which_strategy.svg", "Figure: which strategy to open first"), 1)
(V3 / "front.md").write_text(front, encoding="utf-8")

md = front + "".join("\n\n" + chapter(n) for n in range(1, 13)) + "\n" + (V3 / "back.md").read_text(encoding="utf-8")
(V3 / "playbook.md").write_text(md, encoding="utf-8")

html = markdown.markdown(md, extensions=["tables", "toc"])
html = re.sub(r'<img alt="[^"]*" src="diagrams/([^"]+)" ?/?>',
              lambda m: (V3 / "diagrams" / m.group(1)).read_text(encoding="utf-8"), html)
css = ("body{font-family:Georgia,'Segoe UI',serif;max-width:820px;margin:2rem auto;padding:0 1rem;line-height:1.6;color:#1f2937}"
       "h1,h2,h3{font-family:'Segoe UI',Arial,sans-serif}h2{margin-top:3rem;border-bottom:2px solid #e5e7eb;padding-bottom:.3rem}"
       "table{border-collapse:collapse;margin:1rem 0;font-size:.92rem}td,th{border:1px solid #d1d5db;padding:.35rem .6rem;text-align:left}"
       "th{background:#f3f4f6}svg{max-width:100%;height:auto;display:block;margin:1rem auto}"
       "@media print{h2{page-break-before:always}}")
(V3 / "playbook.html").write_text(
    f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>The Backtested Playbook</title>'
    f"<style>{css}</style></head><body>{html}</body></html>", encoding="utf-8")
print(len(md.split()), "words;", html.count("<svg"), "diagrams inline")
