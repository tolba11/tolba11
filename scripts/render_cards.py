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

def hero(asof, mobile=False):
    W, H = (640, 930) if mobile else (1200, 470)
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
             + ("" if mobile else t(170, 45, "FINANCE x AI SYSTEMS", "m", 13, MUTED))
             + f'<circle cx="{W-80}" cy="40" r="4" fill="{GREEN}"{anim("live", 1.6, 0, "ease-in-out", "infinite")}/>'
             + t(W - 68, 45, "LIVE", "mb", 12, GREEN)
             + "</g>")
    b.append(f'<line x1="32" y1="70" x2="{W-32}" y2="70" stroke="{LINE}"/>')

    # name, subtitle
    if mobile:
        b.append(f'<g{anim("up", .9, .25)}>'
                 + t(26, 186, "Yassin Tolba", "s", 112, "url(#shine)", 'letter-spacing="-1"') + "</g>")
        b.append(f'<g{anim("up", .9, .5)}>' + t(32, 246, "Building software for", "si", 40, MUTED)
                 + t(32, 292, "financial services", "si", 40, MUTED) + "</g>")
    else:
        b.append(f'<g{anim("up", .9, .25)}>'
                 + t(28, 196, "Yassin Tolba", "s", 128, "url(#shine)", 'letter-spacing="-1"') + "</g>")
        b.append(f'<g{anim("up", .9, .5)}>' + t(34, 250, "Building software for financial services", "si", 40, MUTED) + "</g>")

    # typed terminal lines
    if mobile:
        lines = [
            ("covering", "investment banking"),
            ("        ", "private equity · venture capital"),
            ("        ", "asset management · public finance"),
            ("building", "enterprise agentic AI"),
            ("        ", "for financial services"),
            ("shipping", "agent desks, research terminals,"),
            ("        ", "deal workflows"),
        ]
        y0, lh, size = 360, 33, 19.5
    else:
        lines = [
            ("covering", "investment banking · private equity"),
            ("        ", "venture capital · asset management · public finance"),
            ("building", "enterprise agentic AI for financial services"),
            ("shipping", "agent desks, research terminals, deal workflows"),
        ]
        y0, lh, size = 296, 26, 15.5
    cw = size * MONO_W
    covers = []
    for i, (k, v) in enumerate(lines):
        y = y0 + i * lh
        n = len(k) + len(v) + 4
        width = n * cw
        delay = 1.1 + i * (0.5 if mobile else 0.75)
        b.append((t(36, y, ">", "mb", size, AMBER) if k.strip() else "") + t(36 + 2 * cw, y, k.strip(), "mb", size, AMBER)
                 + t(36 + (len(k) + 4) * cw, y, v, "m", size, PAPER))
        if not STATIC:
            # a cover that slides away in character sized steps = typewriter
            covers.append(f'<rect x="{30}" y="{y-size-2:.0f}" width="{width+12:.0f}" height="{size*1.6:.0f}" fill="{INK}" class="lft" '
                     f'style="animation:typ{i} .7s steps({n}) {delay:.2f}s both"/>')
    b.append('<g clip-path="url(#typeclip)">' + "".join(covers) + "</g>")
    cur_t = 1.1 + len(lines) * (0.5 if mobile else 0.75)
    cursor_x = 36 + (len(lines[-1][0]) + len(lines[-1][1]) + 5) * cw
    b.append(f'<rect x="{cursor_x:.0f}" y="{y0 + (len(lines)-1)*lh - size*.9:.0f}" width="{size*.58:.0f}" height="{size*1.15:.0f}" fill="{AMBER}"'
             + ("" if STATIC else f' style="animation:fade .01s {cur_t:.2f}s both, blink 1.05s steps(1) {cur_t:.2f}s infinite"')
             + "/>")

    # chart panel
    px, py, pw, ph = (32, 600, 576, 236) if mobile else (812, 92, 356, 236)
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
    n, cx0 = 20, px + 26
    cxw = (pw - 82) / n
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
             + t(px + pw - 47, last_y + 4.5, "SHIP", "mb", 12, ON_ACCENT) + "</g>")

    # ticker tape
    ty = H - 44
    b.append(f'<rect x="0" y="{ty-24}" width="{W}" height="{H-ty+24}" fill="{PANEL}"/>'
             f'<line x1="0" y1="{ty-24}" x2="{W}" y2="{ty-24}" stroke="{LINE}"/>')
    items = [
        ("INVESTMENT BANKING", "AGENTS", True), ("PRIVATE EQUITY", "DILIGENCE", True),
        ("VENTURE CAPITAL", "SOURCING", True), ("ASSET MANAGEMENT", "RESEARCH", True),
        ("PUBLIC FINANCE", "ANALYSIS", True), ("ENTERPRISE AGENTIC AI", "IN PRODUCTION", True),
        ("AS OF", asof, False),
    ]
    tsize = 14
    tcw = tsize * MONO_W
    seq, x = [], 0.0
    for k, v, up in items:
        seq.append(t(x, ty + 12, k, "mb", tsize, PAPER))
        x += (len(k) + 1) * tcw
        if v:
            seq.append(t(x, ty + 12, v, "m", tsize, AMBER))
            x += (len(v) + 1) * tcw
        if up:
            seq.append(tri_up(x, ty + 11, 9))
            x += 2 * tcw
        seq.append(f'<circle cx="{x + 1.5*tcw:.1f}" cy="{ty+7}" r="2" fill="{DIM}"/>')
        x += 3 * tcw
    tape_w = x
    group = "".join(seq)
    speed = 55  # px per second
    b.append(f'<g class="tape"><g>{group}</g><g transform="translate({tape_w:.1f} 0)">{group}</g></g>')
    css = (f".tape{{animation:tape {tape_w/speed:.1f}s linear infinite}}"
           f"@keyframes tape{{from{{transform:translateX(0)}}to{{transform:translateX(-{tape_w:.1f}px)}}}}")
    for i, (k, v) in enumerate(lines):
        n = len(k) + len(v) + 4
        css += f"@keyframes typ{i}{{from{{transform:translateX(0)}}to{{transform:translateX({n*size*MONO_W+12:.0f}px)}}}}"
    # the typing covers must not spill over the chart panel once slid away
    b.insert(1, f'<defs><clipPath id="typeclip"><rect x="0" y="0" width="{W - 3 if mobile else 800}" height="{H}"/></clipPath></defs>')
    b.append("</g>")
    body = "".join(b)
    return svg(W, H, body, ["serif", "serif-italic", "mono", "mono-bold"], css,
               "Yassin Tolba: Building software for financial services")


# ── project tiles ────────────────────────────────────────────────────────

def icon(kind, accent, d):
    """Animated glyph for each capability tile (box ~ x 28..200, y 70..180)."""
    g = []
    if kind == "agents":
        cx, cy = 92, 128
        nodes = [(36, 92), (150, 86), (34, 168), (156, 166), (92, 70)]
        for i, (x, y) in enumerate(nodes):
            g.append(f'<line x1="{cx}" y1="{cy}" x2="{x}" y2="{y}" stroke="{accent}" stroke-width="2" '
                     f'pathLength="1" stroke-dasharray="1" stroke-opacity=".6"'
                     + ("" if STATIC else f' style="animation:draw .5s ease-out {d+.2+i*.08:.2f}s both"') + "/>")
        for i, (x, y) in enumerate(nodes):
            g.append(f'<g class="fb"{anim("pop", .45, d + .6 + i*.08)}><circle cx="{x}" cy="{y}" r="9" fill="{INK}" '
                     f'stroke="{accent}" stroke-width="2"/></g>')
        g.append(f'<circle cx="{cx}" cy="{cy}" r="16" fill="none" stroke="{accent}" stroke-width="1.5" class="fb"'
                 + ("" if STATIC else f' style="animation:ring 2.2s ease-out {d+1.4:.2f}s infinite"') + "/>")
        g.append(f'<g class="fb"{anim("pop", .5, d + .3)}><circle cx="{cx}" cy="{cy}" r="16" fill="{accent}"/></g>')
    elif kind == "terminals":
        hs = [34, 58, 44, 76, 62, 96, 84, 112]
        for i, h in enumerate(hs):
            x = 30 + i * 21
            g.append(f'<rect x="{x}" y="{184-h}" width="13" height="{h}" rx="2" fill="{accent}" '
                     f'fill-opacity="{.35 + .65*i/len(hs):.2f}" class="bot"{anim("grow", .55, d + .3 + i*.07)}/>')
        g.append(f'<path d="M30 150 L72 132 L114 138 L156 104 L198 78" pathLength="1" fill="none" stroke="{PAPER}" '
                 f'stroke-width="2" stroke-dasharray="1" stroke-linecap="round"'
                 + ("" if STATIC else f' style="animation:draw 1s ease-out {d+1.0:.2f}s both"') + "/>")
        g.append(f'<circle cx="198" cy="78" r="5" fill="{PAPER}"{anim("pop", .4, d + 1.9)} class="fb"/>')
    else:  # workflows
        boxes = [(28, 108), (98, 108), (168, 108)]
        for i, (x, y) in enumerate(boxes):
            g.append(f'<g class="fb"{anim("pop", .45, d + .3 + i*.35)}><rect x="{x}" y="{y}" width="48" height="48" rx="10" '
                     f'fill="{PANEL}" stroke="{accent}" stroke-width="2"/>'
                     f'<rect x="{x+12}" y="{y+16}" width="24" height="4" rx="2" fill="{accent}"/>'
                     f'<rect x="{x+12}" y="{y+26}" width="16" height="4" rx="2" fill="{accent}" fill-opacity=".5"/></g>')
            if i < 2:
                ax = x + 52
                g.append(f'<path d="M{ax} {y+24} L{ax+14} {y+24} M{ax+9} {y+19} L{ax+14} {y+24} L{ax+9} {y+29}" '
                         f'pathLength="1" fill="none" stroke="{PAPER}" stroke-width="2" stroke-dasharray="1" '
                         f'stroke-linecap="round" stroke-linejoin="round"'
                         + ("" if STATIC else f' style="animation:draw .35s ease-out {d+.55+i*.35:.2f}s both"') + "/>")
        g.append(f'<g class="fb"{anim("pop", .45, d + 1.5)}><circle cx="216" cy="108" r="9" fill="{GREEN}"/>'
                 f'<path d="M212 108 l3 3 l5 -6" stroke="{INK}" stroke-width="2" fill="none" '
                 f'stroke-linecap="round" stroke-linejoin="round"/></g>')
    return "".join(g)


def tile_body(idx, accent, kind, name, desc, tag, delay):
    W, H = 400, 300
    b = [f'<g class="card"{anim("swing", 1.0, delay)}>', frame(W, H)]
    b.append(f'<rect x="28" y="0" width="64" height="4" rx="2" fill="{accent}"/>')
    b.append(t(28, 44, f"{idx:02d}", "mb", 12.5, accent) + t(56, 44, tag, "m", 12.5, MUTED))
    b.append(f'<circle cx="360" cy="40" r="17" fill="none" stroke="{accent}" stroke-width="1.5" class="fb"'
             + ("" if STATIC else f' style="animation:ring 2.4s ease-out {delay+1.9:.2f}s infinite"') + "/>")
    b.append(f'<circle cx="360" cy="40" r="17" fill="{PANEL}" stroke="{LINE}"/>' + arrow_ne(360, 40, 5.5, accent))
    b.append(icon(kind, accent, delay))
    b.append(f'<g{anim("up", .6, delay + 0.9)}>' + t(28, 230, name, "s", 34, PAPER) + "</g>")
    for i, line in enumerate(desc):
        b.append(f'<g{anim("up", .6, delay + 1.05 + i*.1)}>' + t(29, 258 + i * 19, line, "m", 12.5, MUTED) + "</g>")
    b.append("</g>")
    return "".join(b)


def tiles_desktop():
    gap = 20
    W, H = 400 * 3 + gap * 2, 300
    parts = []
    for i, (_, kw) in enumerate(TILES):
        parts.append(f'<g transform="translate({i*(400+gap)} 0)">{tile_body(**kw)}</g>')
    return svg(W, H, "".join(parts), ["serif", "mono", "mono-bold"], ".card{transform-origin:50% 100%}",
               "Agentic desks, research terminals, deal workflows")


def tiles_mobile():
    W, RH = 640, 200
    H = RH * len(TILES) + 16 * (len(TILES) - 1)
    parts = []
    for i, (_, kw) in enumerate(TILES):
        y = i * (RH + 16)
        d = 0.15 * i
        a = kw["accent"]
        g = [f'<g transform="translate(0 {y})"><g class="card"{anim("swing", 1.0, d)}>', frame(W, RH)]
        g.append(f'<rect x="0" y="28" width="4" height="64" rx="2" fill="{a}"/>')
        g.append(f'<g transform="translate(6 -40) scale(.95)">{icon(kw["kind"], a, d)}</g>')
        g.append(t(272, 52, f'{kw["idx"]:02d}', "mb", 15, a) + t(304, 52, kw["tag"], "m", 15, MUTED))
        g.append(f'<g{anim("up", .6, d + .9)}>' + t(270, 104, kw["name"], "s", 42, PAPER) + "</g>")
        for j, line in enumerate(kw["desc"]):
            g.append(f'<g{anim("up", .6, d + 1.05 + j*.1)}>' + t(272, 140 + j * 24, line, "m", 15, MUTED) + "</g>")
        g.append("</g></g>")
        parts.append("".join(g))
    return svg(W, H, "".join(parts), ["serif", "mono", "mono-bold"], ".card{transform-origin:50% 100%}",
               "Agentic desks, research terminals, deal workflows")


TILES = [
    ("agents", dict(idx=1, accent=AMBER, kind="agents", name="Agentic desks", tag="AGENTS",
                    desc=["Specialist agents that run named", "methods and hand work to each other."],
                    delay=0.0)),
    ("terminals", dict(idx=2, accent=BLUE, kind="terminals", name="Research terminals", tag="MARKETS",
                       desc=["Market and research terminals built", "for how analysts actually work."],
                       delay=0.15)),
    ("workflows", dict(idx=3, accent=GREEN, kind="workflows", name="Deal workflows", tag="EXECUTION",
                       desc=["Mandates automated end to end, from", "first read to final deliverable."],
                       delay=0.3)),
]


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
    cards = {"hero.svg": hero(asof), "btn-linkedin.svg": button("LINKEDIN", BLUE, 200),
             "btn-terminal.svg": button("LIVE TERMINAL", GREEN, 250)}
    cards["hero-mobile.svg"] = hero(asof, mobile=True)
    cards["tiles.svg"] = tiles_desktop()
    cards["tiles-mobile.svg"] = tiles_mobile()
    for name, data in cards.items():
        (OUT / name).write_text(data, encoding="utf-8")
        print(f"{name:28s} {len(data)/1024:6.1f} KB")


if __name__ == "__main__":
    main()
