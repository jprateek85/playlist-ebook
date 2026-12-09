"""SVG schematics for The Minervini Playbook (illustrations of the rules, not market data).
Run: uv run python make_minervini_diagrams.py"""
from pathlib import Path

OUT = Path(__file__).parent / "output" / "Mark Minervini" / "playbook_source" / "diagrams"
OUT.mkdir(parents=True, exist_ok=True)
INK, MUTED, GRID = "#1f2937", "#6b7280", "#e5e7eb"
BLUE, GREEN, RED, AMBER = "#2563eb", "#16a34a", "#dc2626", "#d97706"


def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'font-family="Segoe UI, Arial, sans-serif" role="img" aria-label="{title}">'
            f'<rect width="{w}" height="{h}" fill="#ffffff"/>'
            f'<text x="{w/2}" y="24" text-anchor="middle" font-size="16" font-weight="600" fill="{INK}">{title}</text>{body}</svg>')


def t(x, y, s, size=12, fill=INK, anchor="middle", weight="400"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'


def line(x1, y1, x2, y2, c=INK, w: float = 2, dash=""):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}"{d}/>'


def poly(pts, c=INK, w=2.5):
    p = " ".join(f"{x},{y}" for x, y in pts)
    return f'<polyline points="{p}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>'


def box(x, y, w, h, s, fill="#eff6ff", stroke=BLUE, size=12):
    rows = s.split("|")
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
    y0 = y + h / 2 - (len(rows) - 1) * 8 + 4
    return out + "".join(t(x + w / 2, y0 + i * 16, r, size) for i, r in enumerate(rows))


def arrow(x1, y1, x2, y2, c=MUTED):
    return line(x1, y1, x2, y2, c, 1.8) + f'<circle cx="{x2}" cy="{y2}" r="3.5" fill="{c}"/>'


def write(name, content):
    (OUT / name).write_text(content, encoding="utf-8")


def d00():
    b = ""
    steps = [("1. Screen", "Trend template|+ fundamentals|Ch 2-3"), ("2. Setup", "VCP, cheats,|power play|Ch 4-5"),
             ("3. Plan", "Stop first,|then size|Ch 6-7"), ("4. Manage", "Break-even,|sell half, trail|Ch 8")]
    for i, (h, s) in enumerate(steps):
        x = 20 + i * 155
        b += box(x, 50, 130, 78, f"{h}|{s}", "#eff6ff", BLUE, 12)
        if i < 3:
            b += arrow(x + 130, 89, x + 155, 89)
    for i, (h, s) in enumerate([("Market (Ch 9)", "Leaders, highs vs lows|your own hit rate"),
                                ("Review (Ch 10)", "Log, numbers,|fix one mistake"),
                                ("Mindset (Ch 11)", "Process over outcome|desk sign, routine")]):
        x = 30 + i * 200
        b += box(x, 175, 180, 56, f"{h}|{s}", "#ecfdf5", GREEN, 11) + arrow(x + 90, 175, x + 90, 135, GREEN)
    b += t(320, 262, "Always in the background: no forced trades, no big losses", 12, MUTED)
    write("d00_workflow.svg", svg(640, 280, b, "The Minervini workflow"))


def d02():
    pts = [(40, 200), (110, 205), (170, 195), (215, 150), (255, 100), (285, 125), (320, 70), (350, 92), (385, 50),
           (430, 55), (470, 75), (520, 150), (570, 215)]
    b = f'<rect x="200" y="40" width="205" height="200" fill="#ecfdf5" opacity="0.8"/>'
    b += poly(pts, BLUE, 3)
    for x, lab, c in [(120, "Stage 1|neglect", MUTED), (302, "Stage 2|advance: BUY here", GREEN),
                      (440, "Stage 3|topping", AMBER), (545, "Stage 4|decline", RED)]:
        a, bb = lab.split("|")
        b += t(x, 258, a, 13, c, "middle", "600") + t(x, 274, bb, 11, c)
    write("d02_stage_cycle.svg", svg(640, 290, b, "The four stages: only buy Stage 2"))


def d04():
    price = [(40, 150), (80, 60), (130, 130), (170, 75), (210, 118), (245, 85), (275, 104), (300, 92), (330, 98)]
    b = line(40, 60, 520, 60, GRID, 1) + line(40, 215, 520, 215, MUTED, 1.2)
    b += poly(price, BLUE, 3) + line(260, 85, 440, 85, RED, 1.6, "5,4")
    b += poly([(330, 98), (360, 92), (390, 70), (440, 40)], GREEN, 3)
    b += t(450, 85, "Pivot", 12, RED, "start") + t(455, 52, "Buy through pivot", 12, GREEN, "start", "600")
    for x, y, s in [(130, 148, "25% pullback"), (210, 136, "15%"), (275, 122, "8%")]:
        b += t(x, y, s, 12, INK, "middle", "600")
    vols = [(60, 40), (100, 30), (140, 34), (180, 24), (220, 20), (260, 14), (290, 8), (320, 7), (360, 20), (390, 46), (420, 60)]
    for i, (x, h) in enumerate(vols):
        c = GREEN if i >= 8 else MUTED
        b += f'<rect x="{x - 8}" y="{215 + 6}" width="14" height="{h * 0.55}" fill="{c}"/>'
    b += t(150, 275, "Volume dries up as pullbacks shrink", 11, MUTED) + t(400, 275, "Surge on the breakout", 11, GREEN)
    write("d04_vcp.svg", svg(640, 290, b, "VCP: each pullback about half the last"))


def d06():
    b = line(60, 50, 60, 250, MUTED, 1.2)
    ys = {"stop": 215, "entry": 190, "be": 140, "half": 100, "trail": 60}
    rows = [(ys["trail"], "Trail: close below 50-day once it reaches your entry", BLUE, ""),
            (ys["half"], "Sell half; back stop near your average gain", GREEN, "$64"),
            (ys["be"], "Up 3x risk: move stop to break-even", AMBER, "$60.50"),
            (ys["entry"], "Entry", INK, "$50"),
            (ys["stop"], "Initial stop (7% here; never more than 10%)", RED, "$46.50")]
    for y, lab, c, price in rows:
        b += line(70, y, 120, y, c, 2.5) + t(130, y + 4, lab, 12, c, "start")
        if price:
            b += t(55, y + 4, price, 11, c, "end")
    b += arrow(60, 215, 60, 62, GREEN)
    write("d06_stop_ladder.svg", svg(640, 270, b, "The stop ladder (example: buy $50)"))


def d07():
    b = line(50, 235, 600, 235, MUTED, 1.2)
    steps = [(70, 25, "25% invested|first toe in the water"), (240, 50, "50%|if trades are working"),
             (410, 100, "100%|only if still working")]
    for x, pct, lab in steps:
        h = pct * 1.7
        b += f'<rect x="{x}" y="{235 - h}" width="130" height="{h}" fill="#dbeafe" stroke="{BLUE}" stroke-width="1.5" rx="4"/>'
        a, c = lab.split("|")
        b += t(x + 65, 235 - h - 8, a, 13, INK, "middle", "600") + t(x + 65, 253, c, 11, MUTED)
    b += arrow(200, 160, 235, 140, GREEN) + arrow(370, 120, 405, 80, GREEN)
    b += t(300, 52, "Stops hitting? Step back down: smaller when losing, bigger when winning.", 12, RED)
    write("d07_exposure_ramp.svg", svg(640, 270, b, "Build exposure only as trades work"))


d00(); d02(); d04(); d06(); d07()
print(sorted(p.name for p in OUT.glob("*.svg")))
