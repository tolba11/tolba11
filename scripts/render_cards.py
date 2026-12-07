"""Render the animated SVG cards for the tolba11 GitHub profile README.

Every card is a self contained SVG: subset fonts are embedded as base64,
motion is CSS keyframes plus SMIL, and nothing loads from the network,
so GitHub's image proxy renders them exactly as designed.

    python scripts/render_cards.py            # animated cards -> cards/
    STATIC=1 python scripts/render_cards.py   # final frame only (for screenshots)
"""

import base64
import datetime as dt
import os
import random
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"
OUT = ROOT / "cards"
STATIC = os.environ.get("STATIC") == "1"

# Palette: white paper, ink type, Bloomberg amber
INK = "#FFFFFF"     # card background
PANEL = "#F6F7F9"   # inset panels, chips
LINE = "#E3E6EB"    # hairlines
PAPER = "#0E1116"   # primary type
MUTED = "#646B77"
DIM = "#B9BEC7"
AMBER = "#E58300"
GREEN = "#0F9F65"
BLUE = "#2F6FEB"
RED = "#E5484D"
ON_ACCENT = "#FFFFFF"

MONO_W = 0.6  # JetBrains Mono advance width, in em


# ── helpers ──────────────────────────────────────────────────────────────

def _font(family, file, weight="400", style="normal"):
    data = base64.b64encode((FONTS / file).read_bytes()).decode()
    return (f"@font-face{{font-family:'{family}';src:url(data:font/woff2;base64,{data}) "
            f"format('woff2');font-weight:{weight};font-style:{style}}}")


FONT_CSS = {
    "serif": _font("IS", "serif.woff2"),
    "serif-italic": _font("IS", "serif-italic.woff2", style="italic"),
    "mono": _font("JB", "mono.woff2"),
    "mono-bold": _font("JB", "mono-bold.woff2", weight="700"),
}

BASE_CSS = """
.s{font-family:'IS',Georgia,serif}.si{font-family:'IS',Georgia,serif;font-style:italic}
.m{font-family:'JB',ui-monospace,Menlo,monospace}.mb{font-family:'JB',ui-monospace,Menlo,monospace;font-weight:700}
.fb{transform-box:fill-box;transform-origin:center}.bot{transform-box:fill-box;transform-origin:50% 100%}
.lft{transform-box:fill-box;transform-origin:0% 50%}
@keyframes up{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@keyframes growx{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}
@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}
@keyframes ring{0%{transform:scale(1);opacity:.8}100%{transform:scale(2.2);opacity:0}}
@keyframes pop{0%{opacity:0;transform:scale(.55)}70%{opacity:1;transform:scale(1.07)}100%{opacity:1;transform:scale(1)}}
@keyframes swing{0%{opacity:0;transform:translateY(46px) rotate(-3deg)}60%{opacity:1;transform:translateY(-7px) rotate(.8deg)}100%{opacity:1;transform:none}}
@keyframes live{0%,100%{opacity:1}50%{opacity:.25}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def anim(name, dur, delay=0.0, ease="cubic-bezier(.2,.7,.2,1)", extra="both"):
    """Inline style for a CSS animation (empty in STATIC mode)."""
    if STATIC:
        return ""
    return f' style="animation:{name} {dur}s {ease} {delay:.2f}s {extra}"'


def smil(markup):
    return "" if STATIC else markup


def svg(w, h, body, fonts, css="", title=""):
    font_css = "".join(FONT_CSS[f] for f in fonts)
    static_css = "*{animation:none!important}" if STATIC else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(title)}"><title>{escape(title)}</title>'
            f"<style>{font_css}{BASE_CSS}{css}{static_css}</style>{body}</svg>")


def frame(w, h, rx=18):
    return (f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="{rx}" fill="{INK}" stroke="{LINE}"/>')


def t(x, y, text, cls="m", size=14, fill=PAPER, extra=""):
    return (f'<text x="{x}" y="{y}" class="{cls}" font-size="{size}" fill="{fill}" {extra}>'
            f"{escape(text)}</text>")


def tri_up(x, y, s=7, fill=GREEN):
    return f'<path d="M{x} {y} l{s/2:.1f} -{s:.1f} l{s/2:.1f} {s:.1f}z" fill="{fill}"/>'


def arrow_ne(cx, cy, s=7, color=PAPER, width=1.8):
    return (f'<path d="M{cx-s} {cy+s} L{cx+s} {cy-s} M{cx-s*.35:.1f} {cy-s} L{cx+s} {cy-s} L{cx+s} {cy+s*.35:.1f}" '
            f'stroke="{color}" stroke-width="{width}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')


def counter(x, y, final, cls, size, fill, begin=0.7, dur=1.3, steps=14, extra=""):
    """Count up from zero by swapping stacked text frames with SMIL <set>."""
    if STATIC:
        return t(x, y, str(final), cls, size, fill, extra)
    vals = sorted({round(final * (1 - (1 - i / steps) ** 3)) for i in range(steps + 1)})
    out, step = [], dur / max(len(vals) - 1, 1)
    for i, v in enumerate(vals):
        on = begin + i * step
        last = i == len(vals) - 1
        hide = "" if last else f'<set attributeName="visibility" to="hidden" begin="{on+step:.2f}s" fill="freeze"/>'
        out.append(f'<text x="{x}" y="{y}" class="{cls}" font-size="{size}" fill="{fill}" {extra} visibility="hidden">'
                   f'{v}<set attributeName="visibility" to="visible" begin="{on:.2f}s" fill="freeze"/>{hide}</text>')
    return "".join(out)


# ── hero ─────────────────────────────────────────────────────────────────

def hero(asof):
    W, H = 1200, 456
    b = [frame(W, H)]
    b.append('<defs>'
             f'<clipPath id="card"><rect width="{W}" height="{H}" rx="18"/></clipPath>'
             '<linearGradient id="shine" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="420" y2="0">'
             f'<stop offset="0" stop-color="{PAPER}"/><stop offset=".42" stop-color="{PAPER}"/>'
             f'<stop offset=".5" stop-color="{AMBER}"/><stop offset=".58" stop-color="{PAPER}"/>'
             f'<stop offset="1" stop-color="{PAPER}"/>'
             + smil('<animateTransform attributeName="gradientTransform" type="translate" dur="7s" begin="0.8s" '
                    'repeatCount="indefinite" values="-700 0;1100 0;1100 0" keyTimes="0;.42;1"/>')
             + '</linearGradient>'
             f'<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">'
             f'<circle cx="1" cy="1" r="1" fill="{LINE}"/></pattern>'
             '</defs>')
    b.append('<g clip-path="url(#card)">')

    # command bar
    b.append(f'<g{anim("fade", .6, .1)}>'
             f'<rect x="32" y="28" width="74" height="24" rx="4" fill="{AMBER}"/>'
             + t(43, 45, "TOLBA", "mb", 13, ON_ACCENT)
             + t(116, 45, "<GO>", "m", 13, AMBER)
             + t(170, 45, "FINANCE x AI SYSTEMS", "m", 13, MUTED)
             + f'<circle cx="1003" cy="40" r="4" fill="{GREEN}"{anim("live", 1.6, 0, "ease-in-out", "infinite")}/>'
             + t(1015, 45, "LIVE", "mb", 12, GREEN)
             + t(1058, 45, "BOS · CAI", "m", 12, MUTED)
             + "</g>")
    b.append(f'<line x1="32" y1="70" x2="{W-32}" y2="70" stroke="{LINE}"/>')

    # name, subtitle
    b.append(f'<g{anim("up", .9, .25)}>'
             + t(28, 196, "Yassin Tolba", "s", 128, "url(#shine)", 'letter-spacing="-1"')
             + "</g>")
    b.append(f'<g{anim("up", .9, .5)}>' + t(34, 250, "Finance, rebuilt as software.", "si", 40, MUTED) + "</g>")

    # typed terminal lines
    lines = [
        ("deals ", "PwC Deals · EFG Hermes · Klaris Capital"),
        ("builds", "AI agent desks for deal teams & family offices"),
        ("study ", "M.S. Financial Mathematics, Babson College"),
    ]
    y0, lh, size = 304, 28, 15.5
    cw = size * MONO_W
    covers = []
    for i, (k, v) in enumerate(lines):
        y = y0 + i * lh
        n = len(k) + len(v) + 4
        width = n * cw
        delay = 1.1 + i * 0.75
        b.append(t(36, y, ">", "mb", size, AMBER) + t(36 + 2 * cw, y, k, "mb", size, AMBER)
                 + t(36 + (len(k) + 4) * cw, y, v, "m", size, PAPER))
        if not STATIC:
            # a cover that slides away in character sized steps = typewriter
            covers.append(f'<rect x="{30}" y="{y-17}" width="{width+12:.0f}" height="24" fill="{INK}" class="lft" '
                     f'style="animation:typ{i} .7s steps({n}) {delay:.2f}s both"/>')
    b.append('<g clip-path="url(#typeclip)">' + "".join(covers) + "</g>")
    cursor_x = 36 + (len(lines[-1][0]) + len(lines[-1][1]) + 5) * cw
    b.append(f'<rect x="{cursor_x:.0f}" y="{y0 + 2*lh - 14}" width="9" height="18" fill="{AMBER}"'
             + ("" if STATIC else ' style="animation:fade .01s 3.4s both, blink 1.05s steps(1) 3.4s infinite"')
             + "/>")

    # chart panel
    px, py, pw, ph = 812, 92, 356, 236
    b.append(f'<g{anim("fade", .8, .4)}>'
             f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="12" fill="{PANEL}" stroke="{LINE}"/>'
             f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="12" fill="url(#dots)" opacity=".7"/>'
             + t(px + 16, py + 26, "TOLBA", "mb", 12.5, PAPER)
             + t(px + 66, py + 26, "Equity  GP", "m", 12.5, AMBER)
             + tri_up(px + pw - 98, py + 25, 8)
             + t(px + pw - 84, py + 26, "BUILDING", "mb", 12, GREEN)
             + "</g>")
    for gy in (py + 70, py + 120, py + 170):
        b.append(f'<line x1="{px+16}" y1="{gy}" x2="{px+pw-60}" y2="{gy}" stroke="{LINE}" stroke-dasharray="3 5"/>')

    rng = random.Random(11)
    n, cx0, cxw = 20, px + 26, 13.6
    lo_y, hi_y = py + ph - 22, py + 50
    price, series = 40.0, []
    for i in range(n):
        o = price
        c = o + rng.uniform(-2.2, 4.6)
        hi, lo = max(o, c) + rng.uniform(.4, 2.2), min(o, c) - rng.uniform(.4, 2.0)
        series.append((o, c, hi, lo))
        price = c
    pmin, pmax = min(s[3] for s in series), max(s[2] for s in series)
    Y = lambda p: lo_y - (p - pmin) / (pmax - pmin) * (lo_y - hi_y)
    ma = []
    for i, (o, c, hi, lo) in enumerate(series):
        x = cx0 + i * cxw
        col = GREEN if c >= o else RED
        top, bot = Y(max(o, c)), Y(min(o, c))
        d = 1.0 + i * 0.07
        b.append(f'<g class="bot"{anim("grow", .5, d)}>'
                 f'<line x1="{x+4:.1f}" y1="{Y(hi):.1f}" x2="{x+4:.1f}" y2="{Y(lo):.1f}" stroke="{col}" stroke-width="1.2"/>'
                 f'<rect x="{x:.1f}" y="{top:.1f}" width="8" height="{max(bot-top, 1.5):.1f}" rx="1" fill="{col}"/></g>')
        window = series[max(0, i - 3): i + 1]
        ma.append((x + 4, Y(sum(s[1] for s in window) / len(window))))
    path = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in ma)
    b.append(f'<path d="{path}" pathLength="1" fill="none" stroke="{AMBER}" stroke-width="2" '
             f'stroke-dasharray="1" stroke-linecap="round"'
             + ("" if STATIC else ' style="animation:draw 1.6s ease-out 1.3s both"') + "/>")
    last_y = ma[-1][1]
    b.append(f'<g{anim("pop", .5, 2.8)} class="fb">'
             f'<rect x="{px+pw-54}" y="{last_y-11:.1f}" width="44" height="22" rx="4" fill="{AMBER}"/>'
             + t(px + pw - 47, last_y + 4.5, "2027", "mb", 12, ON_ACCENT) + "</g>")

    # ticker tape
    ty = 412
    b.append(f'<rect x="0" y="{ty-24}" width="{W}" height="{H-ty+24}" fill="{PANEL}"/>'
             f'<line x1="0" y1="{ty-24}" x2="{W}" y2="{ty-24}" stroke="{LINE}"/>')
    items = [
        ("DEAL FLOOR", "42 AGENTS", True), ("FAMILY OFFICE DESK", "7 SEATS", True),
        ("PYRAMID TERMINAL", "LIVE", True), ("PWC DEALS", "6 LIVE ENGAGEMENTS", True),
        ("VCIC @ BU", "3RD PLACE", True), ("OFFSET.AI", "ACQ. BY ROGO", True),
        ("BABSON M.S. FIN MATH", "DEC 2026", True), ("NCAA D1", "SWIMMER", True),
        ("ARABIC · ENGLISH · FRENCH", "", False), ("AS OF", asof, False),
    ]
    size = 14
    cw = size * MONO_W
    seq, x = [], 0.0
    for k, v, up in items:
        seq.append(t(x, ty + 12, k, "mb", size, PAPER))
        x += (len(k) + 1) * cw
        if v:
            seq.append(t(x, ty + 12, v, "m", size, AMBER))
            x += (len(v) + 1) * cw
        if up:
            seq.append(tri_up(x, ty + 11, 9))
            x += 2 * cw
        seq.append(f'<circle cx="{x + 1.5*cw:.1f}" cy="{ty+7}" r="2" fill="{DIM}"/>')
        x += 3 * cw
    tape_w = x
    group = "".join(seq)
    speed = 55  # px per second
    b.append(f'<g class="tape"><g>{group}</g><g transform="translate({tape_w:.1f} 0)">{group}</g></g>')
    css = (f".tape{{animation:tape {tape_w/speed:.1f}s linear infinite}}"
           f"@keyframes tape{{from{{transform:translateX(0)}}to{{transform:translateX(-{tape_w:.1f}px)}}}}")
    for i, (k, v) in enumerate(lines):
        n = len(k) + len(v) + 4
        css += f"@keyframes typ{i}{{from{{transform:translateX(0)}}to{{transform:translateX({n*15.5*MONO_W+12:.0f}px)}}}}"
    # the typing covers must not spill over the chart panel once slid away
    b.insert(1, f'<defs><clipPath id="typeclip"><rect x="0" y="0" width="800" height="{H}"/></clipPath></defs>')
    b.append("</g>")
    body = "".join(b)
    return svg(W, H, body, ["serif", "serif-italic", "mono", "mono-bold"], css,
               "Yassin Tolba: Finance, rebuilt as software")


# ── project tiles ────────────────────────────────────────────────────────

def tile(idx, accent, big, unit, name, desc, tag, delay):
    W, H = 400, 300
    b = [f'<g class="card"{anim("swing", 1.0, delay)}>', frame(W, H)]
    b.append(f'<rect x="28" y="0" width="64" height="4" rx="2" fill="{accent}"/>')
    b.append(t(28, 44, f"{idx:02d}", "mb", 12.5, accent) + t(56, 44, tag, "m", 12.5, MUTED))
    # link badge with pulsing ring
    b.append(f'<circle cx="360" cy="40" r="17" fill="none" stroke="{accent}" stroke-width="1.5" class="fb"'
             + ("" if STATIC else f' style="animation:ring 2.4s ease-out {delay+1.9:.2f}s infinite"') + "/>")
    b.append(f'<circle cx="360" cy="40" r="17" fill="{PANEL}" stroke="{LINE}"/>' + arrow_ne(360, 40, 5.5, accent))
    b.append(counter(24, 172, big, "s", 132, accent, begin=delay + 0.55, extra='letter-spacing="-2"'))
    num_w = len(str(big)) * 132 * (0.45 if len(str(big)) > 1 else 0.36)
    b.append(f'<g{anim("fade", .5, delay + 1.9)}>' + t(22 + num_w, 170, unit, "mb", 14, PAPER) + "</g>")
    b.append(f'<g{anim("up", .6, delay + 0.9)}>' + t(28, 222, name, "s", 34, PAPER) + "</g>")
    for i, line in enumerate(desc):
        b.append(f'<g{anim("up", .6, delay + 1.05 + i*.1)}>' + t(29, 252 + i * 20, line, "m", 12.5, MUTED) + "</g>")
    b.append("</g>")
    return svg(W, H, "".join(b), ["serif", "mono", "mono-bold"], ".card{transform-origin:50% 100%}",
               f"{name}: {big} {unit.lower()}")


TILES = [
    ("deal-floor", dict(idx=1, accent=AMBER, big=42, unit="AGENTS", name="Deal Floor",
                        desc=["Investment banking agents chained", "into six mandates on Claude."],
                        tag="INVESTMENT BANKING", delay=0.0)),
    ("family-office", dict(idx=2, accent=GREEN, big=7, unit="SEATS", name="Family Office Desk",
                           desc=["Self grading specialist seats, and", "a reviewer that checks every number."],
                           tag="WEALTH", delay=0.15)),
    ("pyramid-terminal", dict(idx=3, accent=BLUE, big=14, unit="FUNCTIONS", name="Pyramid Terminal",
                              desc=["Bloomberg style terminal with a", "9 agent equity research pipeline."],
                              tag="MARKETS", delay=0.3)),
]


# ── track record ─────────────────────────────────────────────────────────

LANES = [
    ("DEALS", AMBER, [("PwC", "Deals Advisory · Cairo"), ("EFG Hermes", "Investment Banking · Cairo"),
                      ("Klaris Capital", "IB Analyst · New York"), ("+ Free Pier · Ubuntu Capital", "")]),
    ("BUILD", GREEN, [("Provenance", "Growth & GTM · Boston"), ("Offset.AI", "Advisory board · acq. by Rogo"),
                      ("Digital Com AI", "AI consulting"), ("Open source", "3 public agent desks")]),
    ("SCHOOL", BLUE, [("Babson College", "M.S. Financial Mathematics"), ("HEC Paris", "Exchange"),
                      ("UMBC", "B.S. Fin. Economics · NCAA D1")]),
]


def track():
    W, H = 1200, 400
    b = [frame(W, H)]
    b.append(f'<g{anim("up", .7, .1)}>' + t(32, 46, "TRACK RECORD", "mb", 13, AMBER)
             + t(32, 92, "Deals by day, systems by night.", "si", 40, PAPER) + "</g>")
    y = 160
    for li, (label, color, items) in enumerate(LANES):
        ld = 0.4 + li * 0.35
        b.append(f'<g{anim("fade", .5, ld)}>' + t(32, y + 5, label, "mb", 12, color) + "</g>")
        b.append(f'<line x1="120" y1="{y}" x2="{W-32}" y2="{y}" stroke="{LINE}" stroke-width="1.5" '
                 f'pathLength="1" stroke-dasharray="1"'
                 + ("" if STATIC else f' style="animation:draw 1.2s ease-out {ld:.2f}s both"') + "/>")
        x = 132
        for ii, (title, sub) in enumerate(items):
            ghost = sub == ""
            tw = len(title) * 13 * MONO_W
            sw = len(sub) * 11 * MONO_W
            pw = max(tw, sw) + 30
            ph = 34 if ghost else 52
            top = y - ph / 2
            d = ld + 0.3 + ii * 0.14
            fill = INK if ghost else PANEL
            stroke = LINE if ghost else color
            g = (f'<rect x="{x}" y="{top}" width="{pw:.0f}" height="{ph}" rx="10" fill="{fill}" stroke="{stroke}" '
                 f'stroke-opacity="{1 if ghost else .55}"/>')
            if ghost:
                g += t(x + 15, y + 5, title, "m", 13, MUTED)
            else:
                g += f'<circle cx="{x}" cy="{y}" r="3.5" fill="{color}"/>'
                g += t(x + 15, y - 3, title, "mb", 13, PAPER) + t(x + 15, y + 15, sub, "m", 11, MUTED)
            b.append(f'<g class="fb"{anim("pop", .55, d)}>{g}</g>')
            x += pw + 18
        y += 82
    return svg(W, H, "".join(b), ["serif-italic", "mono", "mono-bold"], "", "Track record")


# ── stack ────────────────────────────────────────────────────────────────

STACK = [
    ("BUILD", GREEN, ["Python", "Streamlit", "Claude API", "Perplexity Sonar", "Agent orchestration",
                      "SKILL.md methods", "GitHub Actions"]),
    ("DESK", AMBER, ["Three statement models", "DCF · LBO · M&A", "Bloomberg Terminal", "Capital IQ",
                     "PitchBook", "FRED"]),
    ("SPEAK", BLUE, ["Arabic", "English", "French"]),
]


def stack():
    W, H = 1200, 330
    b = [frame(W, H)]
    b.append(f'<g{anim("up", .7, .1)}>' + t(32, 46, "THE STACK", "mb", 13, AMBER)
             + t(32, 92, "A banker's desk, an engineer's toolkit.", "si", 40, PAPER) + "</g>")
    y = 150
    for ri, (label, color, chips) in enumerate(STACK):
        b.append(f'<g{anim("fade", .5, .4 + ri*.3)}>' + t(32, y + 5, label, "mb", 12, color) + "</g>")
        x = 120
        for ci, chip in enumerate(chips):
            cw = len(chip) * 13 * MONO_W + 30
            d = 0.5 + ri * 0.3 + ci * 0.07
            b.append(f'<g class="fb"{anim("pop", .5, d)}>'
                     f'<rect x="{x}" y="{y-17}" width="{cw:.0f}" height="34" rx="17" fill="{PANEL}" '
                     f'stroke="{color}" stroke-opacity=".45"/>'
                     f'<circle cx="{x+15}" cy="{y}" r="3" fill="{color}"/>'
                     + t(x + 25, y + 4.5, chip, "m", 13, PAPER) + "</g>")
            x += cw + 12
        y += 58
    return svg(W, H, "".join(b), ["serif-italic", "mono"], "", "Stack")


# ── buttons ──────────────────────────────────────────────────────────────

def button(label, accent, w):
    H = 54
    b = [frame(w, H, 27), f'<circle cx="27" cy="27" r="5" fill="{accent}"/>',
         t(44, 32, label, "mb", 14, PAPER), arrow_ne(w - 28, 27, 5, accent)]
    return svg(w, H, "".join(b), ["mono-bold"], "", label)


# ── main ─────────────────────────────────────────────────────────────────

def main():
    OUT.mkdir(exist_ok=True)
    asof = dt.date.today().strftime("%d %b %Y").upper()
    cards = {"hero.svg": hero(asof), "track.svg": track(), "stack.svg": stack(),
             "btn-linkedin.svg": button("LINKEDIN", BLUE, 200),
             "btn-email.svg": button("EMAIL", AMBER, 160),
             "btn-terminal.svg": button("LIVE TERMINAL", GREEN, 250)}
    for name, kw in TILES:
        cards[f"tile-{name}.svg"] = tile(**kw)
    for name, data in cards.items():
        (OUT / name).write_text(data, encoding="utf-8")
        print(f"{name:28s} {len(data)/1024:6.1f} KB")


if __name__ == "__main__":
    main()
