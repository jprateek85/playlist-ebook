"""Generate the playbook's SVG diagrams. Run: uv run python make_diagrams.py
Schematics are illustrations of the rules; bar charts use numbers stated in the videos."""
from pathlib import Path

OUT = Path(__file__).parent / "output" / "Backtested by Groww" / "playbook_v3" / "diagrams"
OUT.mkdir(parents=True, exist_ok=True)

INK, MUTED, GRID = "#1f2937", "#6b7280", "#e5e7eb"
BLUE, GREEN, RED, AMBER = "#2563eb", "#16a34a", "#dc2626", "#d97706"


def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'font-family="Segoe UI, Arial, sans-serif" role="img" aria-label="{title}">'
            f'<rect width="{w}" height="{h}" fill="#ffffff"/>'
            f'<text x="{w/2}" y="24" text-anchor="middle" font-size="16" font-weight="600" fill="{INK}">{title}</text>'
            f'{body}</svg>')


def t(x, y, s, size=12, fill=INK, anchor="middle", weight="400"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'


def line(x1, y1, x2, y2, c=INK, w: float = 2, dash=""):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}"{d}/>'


def poly(pts, c=INK, w=2.5):
    p = " ".join(f"{x},{y}" for x, y in pts)
    return f'<polyline points="{p}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>'


def box(x, y, w, h, s, fill="#eff6ff", stroke=BLUE, size=12):
    lines = s.split("|")
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
    y0 = y + h / 2 - (len(lines) - 1) * 8 + 4
    for i, ln in enumerate(lines):
        out += t(x + w / 2, y0 + i * 16, ln, size)
    return out


def arrow(x1, y1, x2, y2, c=MUTED):
    return (line(x1, y1, x2, y2, c, 1.8) +
            f'<circle cx="{x2}" cy="{y2}" r="3.5" fill="{c}"/>')


def write(name, content):
    (OUT / name).write_text(content, encoding="utf-8")


# 1. Strike returns by move size (ch1)
def d01():
    data = [("Nifty moves under 0.25%", (4, -1, -10)),
            ("Nifty moves 0.5% to 1%", (38, 46, 49)),
            ("Nifty moves over 1%", (91, 127, 173))]
    names, cols = ("ITM", "ATM", "OTM"), (BLUE, GREEN, AMBER)
    x0, y0, scale = 70, 250, 1.05  # y0 = zero line
    b = line(x0, y0, 620, y0, MUTED, 1.2)
    for v in (0, 50, 100, 150):
        yy = y0 - v * scale
        b += line(x0, yy, 620, yy, GRID, 1) + t(x0 - 8, yy + 4, f"{v}%", 11, MUTED, "end")
    for gi, (label, vals) in enumerate(data):
        gx = x0 + 20 + gi * 185
        for i, v in enumerate(vals):
            h = abs(v) * scale
            y = y0 - h if v >= 0 else y0
            b += f'<rect x="{gx + i * 48}" y="{y}" width="40" height="{max(h, 2)}" fill="{cols[i]}" rx="3"/>'
            b += t(gx + i * 48 + 20, (y - 6) if v >= 0 else (y + h + 14), f"{v:+d}%", 11, INK)
        b += t(gx + 70, 285, label, 12, INK)
    b += "".join(f'<rect x="{440 + i * 62}" y="40" width="12" height="12" fill="{cols[i]}"/>' +
                 t(456 + i * 62, 51, names[i], 12, INK, "start") for i in range(3))
    write("d01_strike_returns.svg",
          svg(640, 300, b, "Return by strike and Nifty move size"))


# 2. ORB: three entry types (ch2)
def d02():
    b = ""
    panels = [("1. Breakout", 20), ("2. Retest", 225), ("3. Reversal", 430)]
    for name, px in panels:
        b += t(px + 90, 52, name, 13, INK, "middle", "600")
        b += f'<rect x="{px}" y="110" width="180" height="70" fill="#f3f4f6" stroke="{MUTED}" stroke-dasharray="4 3"/>'
        b += t(px + 90, 105, "range high", 10, MUTED) + t(px + 90, 196, "range low", 10, MUTED)
    # breakout: path goes up through the high and keeps going
    b += poly([(30, 150), (70, 135), (110, 160), (150, 100), (190, 70)], BLUE)
    b += t(110, 232, "Close above the high = long", 11) + t(110, 248, "Stop: range low", 11, RED)
    # retest: break, return inside, break again
    b += poly([(235, 150), (270, 100), (305, 150), (340, 95), (385, 70)], BLUE)
    b += t(315, 232, "Wait for the pullback inside,", 11) + t(315, 248, "then close above again = long", 11)
    # reversal: break up, fall back, close below the low
    b += poly([(440, 150), (475, 100), (510, 150), (550, 205), (600, 235)], BLUE)
    b += t(520, 262, "Fails above, closes below the low = short", 11)
    b += t(320, 286, "All three: exit by 3:29 pm if the stop is not hit", 11, MUTED)
    write("d02_orb_paths.svg", svg(640, 300, b, "Opening range: three ways to enter"))


def bars(name, title, items, unit, sub):
    mx = max(abs(v) for _, v in items)
    x0, y0, h = 80, 235, 160
    scale = h / mx
    zero = y0 - h * (max(v for _, v in items) / (max(v for _, v in items) - min(0, min(v for _, v in items))))
    b = ""
    top = max(v for _, v in items)
    low = min(0, min(v for _, v in items))
    scale = h / (top - low)
    zero = 70 + top * scale
    b += line(x0, zero, 600, zero, MUTED, 1.2)
    n = len(items)
    bw = 70
    gap = (520 - n * bw) / (n + 1)
    for i, (lab, v) in enumerate(items):
        x = x0 + gap + i * (bw + gap)
        ht = abs(v) * scale
        y = zero - ht if v >= 0 else zero
        col = BLUE if v >= 0 else RED
        b += f'<rect x="{x}" y="{y}" width="{bw}" height="{max(ht, 2)}" fill="{col}" rx="3"/>'
        b += t(x + bw / 2, (y - 6) if v >= 0 else (y + ht + 14), f"{v:+,}", 12, INK)
        b += t(x + bw / 2, 262, lab, 12, INK)
    b += t(320, 284, sub, 11, MUTED)
    write(name, svg(640, 300, b, title))


# 3. VWAP flow (ch3)
def d03():
    b = box(220, 40, 200, 44, "9:25 candle closes at 9:30|Compare it with VWAP", "#f3f4f6", MUTED)
    b += box(40, 130, 210, 50, "Closes ABOVE VWAP|Go LONG", "#ecfdf5", GREEN)
    b += box(390, 130, 210, 50, "Closes BELOW VWAP|Go SHORT", "#fef2f2", RED)
    b += arrow(270, 84, 145, 130) + arrow(370, 84, 495, 130)
    b += box(150, 230, 340, 46, "Exit when a 5-minute candle closes across VWAP|(VWAP is your trailing stop). Otherwise out at 3:15 pm", "#eff6ff", BLUE, 12)
    b += arrow(145, 180, 260, 230) + arrow(495, 180, 380, 230)
    write("d03_vwap_flow.svg", svg(640, 300, b, "VWAP opening continuation"))


# 4. EMA stop and reverse (ch4, reused in ch10)
def d04():
    price = [(40, 200), (90, 190), (140, 215), (190, 185), (240, 140), (290, 110), (340, 130), (390, 175), (440, 215), (490, 205), (540, 150), (590, 120)]
    fast = [(40, 198), (90, 195), (140, 205), (190, 195), (240, 160), (290, 125), (340, 125), (390, 155), (440, 195), (490, 205), (540, 170), (590, 135)]
    slow = [(40, 175), (90, 180), (140, 190), (190, 195), (240, 185), (290, 165), (340, 150), (390, 155), (440, 175), (490, 190), (540, 190), (590, 170)]
    b = poly(price, "#9ca3af", 1.5) + poly(slow, AMBER, 2.5) + poly(fast, BLUE, 2.5)
    b += f'<circle cx="215" cy="190" r="6" fill="{GREEN}"/>' + t(215, 215, "Fast crosses up: LONG", 11, GREEN)
    b += f'<circle cx="385" cy="155" r="6" fill="{RED}"/>' + t(385, 240, "Fast crosses down: close long, go SHORT", 11, RED)
    b += f'<circle cx="525" cy="190" r="6" fill="{GREEN}"/>' + t(525, 215, "Cross up: flip to LONG", 11, GREEN)
    b += t(100, 62, "Blue: fast EMA (9)", 11, BLUE, "start") + t(100, 78, "Orange: slow EMA (21)", 11, AMBER, "start")
    b += t(320, 262, "You are always in a trade: each exit is the opposite entry. Flat by 3:15 pm.", 12)
    write("d04_ema_stop_and_reverse.svg", svg(640, 280, b, "9/21 EMA stop-and-reverse (15-minute Nifty)"))


# 5. Option selling payoffs (ch5)
def d05():
    b = ""
    panels = [("Short straddle", 15, [(0, 200), (70, 90), (100, 60), (130, 90), (200, 200)]),
              ("Short strangle", 225, [(0, 200), (50, 100), (70, 60), (130, 60), (150, 100), (200, 200)]),
              ("Iron condor", 435, [(0, 150), (40, 150), (70, 100), (80, 60), (120, 60), (130, 100), (160, 150), (200, 150)])]
    for name, px, pts in panels:
        b += t(px + 100, 55, name, 13, INK, "middle", "600")
        b += line(px, 140, px + 200, 140, MUTED, 1.2, "4 3") + t(px + 100, 252, "Nifty at expiry", 10, MUTED)
        shifted = [(px + x, y + 40) for x, y in pts]
        b += poly(shifted, GREEN if name != "" else INK)
    b += t(115, 82, "Most profit if Nifty ends near the strike", 10, MUTED)
    b += t(325, 82, "Wider profit zone, smaller premium", 10, MUTED)
    b += t(535, 82, "Wings cap the loss", 10, MUTED)
    b += t(320, 282, "Higher line = more profit. The dashed line is break-even.", 11, MUTED)
    write("d05_option_selling_payoffs.svg", svg(640, 300, b, "Option selling structures: shape of profit at expiry"))


# 6. OI levels (ch6)
def d06():
    b = line(60, 90, 580, 90, RED, 2, "6 4") + t(585, 94, "Highest call OI = resistance", 11, RED, "start")
    b += line(60, 190, 580, 190, GREEN, 2, "6 4") + t(585, 194, "Highest put OI = support", 11, GREEN, "start")
    b += poly([(70, 150), (140, 130), (210, 160), (280, 140), (350, 175), (420, 205), (470, 225)], BLUE)
    b += f'<circle cx="420" cy="205" r="6" fill="{AMBER}"/>' + t(420, 245, "A 1-minute candle closes below support: SELL", 11, AMBER)
    b += line(430, 190, 430, 120, RED, 1.5) + t(445, 118, "Stop: other side of the level", 11, RED, "start")
    b += line(480, 205, 480, 255, GREEN, 1.5) + t(492, 262, "Target: twice the risk", 11, GREEN, "start")
    b += t(320, 285, "Mirror image above resistance: BUY. Exit at the stop, target, or 3:25 pm.", 11, MUTED)
    write("d06_oi_levels.svg", svg(720, 300, b, "Open-interest levels: trade the break"))


# 8. Gaps (ch8)
def d08():
    b = line(40, 200, 600, 200, MUTED, 1.5, "5 3") + t(45, 216, "Previous close", 11, MUTED, "start")
    zones = [("Small gap up (0.25-0.50%)", 60, 165, "FADE: trade back toward the previous close", GREEN),
             ("Large gap (above 0.75%)", 340, 120, "FOLLOW: trade with the gap", BLUE)]
    for lab, x, y, act, col in zones:
        b += t(x + 100, 52, lab, 13, INK, "middle", "600")
        b += line(x, 200, x, y, MUTED, 2) + f'<circle cx="{x}" cy="{y}" r="4" fill="{INK}"/>' + t(x + 14, y - 8, "Open", 11, MUTED, "start")
    b += arrow(110, 165, 190, 195, GREEN) + arrow(390, 120, 480, 70, BLUE)
    b += t(160, 240, "FADE: trade back toward", 11, GREEN) + t(160, 256, "the previous close", 11, GREEN)
    b += t(440, 240, "FOLLOW: trade with the gap", 11, BLUE)
    b += t(320, 286, "Ignore gaps under 0.25%. One trade a day; risk the same amount each time.", 11, MUTED)
    write("d08_gap_fade_follow.svg", svg(640, 300, b, "Opening gaps: fade the small ones, follow the large ones"))


# 11. Tail put hedge (ch11)
def d11():
    b = line(60, 150, 600, 150, GRID, 1) + line(330, 50, 330, 245, GRID, 1)
    b += t(60, 262, "Nifty falls", 11, MUTED, "start") + t(600, 262, "Nifty rises", 11, MUTED, "end")
    b += poly([(60, 235), (600, 60)], MUTED, 2)  # ETF alone
    b += poly([(60, 207), (140, 202), (200, 200), (330, 150), (600, 62)], GREEN, 3)  # with puts
    b += t(120, 100, "Core ETF alone", 12, MUTED, "start") + line(105, 96, 118, 96, MUTED, 2)
    b += t(120, 120, "ETF + 1% in far out-of-the-money puts", 12, GREEN, "start") + line(105, 116, 118, 116, GREEN, 3)
    b += t(130, 232, "Big fall: the puts pay and cushion the loss", 11, GREEN, "start")
    b += t(470, 215, "Small cost: puts expire each month", 11, MUTED)
    write("d11_tail_put_hedge.svg", svg(640, 280, b, "Tail puts: cheap crash insurance (schematic)"))


# 0. Which strategy when (front)
def d00():
    b = box(230, 40, 180, 40, "What do you want to do?", "#f3f4f6", MUTED)
    cols = [("Buy options|on Nifty", "Ch 1: pick the strike|by the move you expect", 20),
            ("Trade the|opening hour", "Ch 2 and 12: opening range|Ch 8: gaps", 180),
            ("Follow the|day's trend", "Ch 3, 4, 9, 10:|VWAP, EMA, Supertrend", 340),
            ("Earn from|selling options", "Ch 5, 6, 7:|straddle, OI levels, MCX", 500)]
    for top, bot, x in cols:
        b += arrow(320, 80, x + 60, 120) + box(x, 120, 120, 50, top, "#eff6ff", BLUE) + arrow(x + 60, 170, x + 60, 195)
        b += box(x - 5, 195, 130, 50, bot, "#ecfdf5", GREEN, 11)
    b += t(320, 282, "Protecting a portfolio in a crash: Ch 11 (tail puts)", 12, MUTED)
    write("d00_which_strategy.svg", svg(640, 300, b, "Which strategy, when"))


d00(); d01(); d02()
bars("d02b_orb_points.svg", "Breakout points by opening-range length",
     [("5-min", -742), ("15-min", 3290), ("30-min", 6739), ("60-min", 8346)], "pts",
     "Before costs, about 1,600 sessions. Longer opening ranges did better.")
d03(); d04(); d05(); d06(); d08(); d11()
print(sorted(p.name for p in OUT.glob("*.svg")))
