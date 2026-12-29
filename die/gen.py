#!/usr/bin/env python3
"""Write die.svg: the profile as the floorplan of a chip.

Every project is a block on the die. A block that saw a push in the last
ACTIVE_DAYS is powered: its status mark pulses and data moves on its routing.
The rest are clock gated: powered down and grey. Standard library only; GITHUB_TOKEN
is optional. The font (Chakra Petch, OFL) is embedded, since images on GitHub
can't load outside fonts.
"""
import base64
import datetime
import json
import os
import random
import urllib.request
from xml.sax.saxutils import escape

USER = "noble6"
JOINED = datetime.date(2023, 10, 21)
ACTIVE_DAYS = 14
HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 860, 540

# key, repos it reads, label, role, x, y, w, h, hue
BLOCKS = [
    ("cpu", ["toffee_kernel_xiaomi_ruan", "kernel_xiaomi_ruan-modules", "device_xiaomi_ruan-6.6"],
     "TOFFEE", "CPU CLUSTER / LINUX 6.6", 70, 92, 300, 210, 258),
    ("gpu", ["strand-blur"], "STRAND-BLUR", "SHADER ARRAY", 385, 92, 250, 210, 198),
    ("dsp", ["resona", "resona-android"], "RESONA", "AUDIO DSP", 650, 92, 140, 130, 338),
    ("pmic", ["BATman"], "BATMAN", "PMIC", 650, 232, 140, 70, 42),
    ("fab", ["strand"], "STRAND", "MEMORY FABRIC", 70, 317, 420, 80, 158),
    ("pmu", ["ember-radeon"], "EMBER", "POWER / THERMAL", 505, 317, 130, 80, 14),
    ("io", ["canon-universal-driver"], "CANON", "I/O HUB", 650, 317, 140, 167, 214),
    ("boot", ["nura-ruan"], "NURA", "BOOT ROM", 70, 412, 205, 72, 92),
    ("rend", ["Orange-GameEngine"], "ORANGE", "RENDER ENGINE", 290, 412, 345, 72, 28),
]

# routing channels: block, list of straight runs (x1, y1, x2, y2), wires per run
ROUTES = [
    ("cpu", [(200, 302, 200, 317)], 12),
    ("gpu", [(420, 302, 420, 317)], 12),
    ("dsp", [(650, 150, 638, 150), (638, 150, 638, 357), (638, 357, 635, 357)], 4),
    ("pmic", [(700, 222, 700, 232)], 10),
    ("pmu", [(490, 335, 505, 335)], 10),
    ("io", [(650, 400, 470, 400), (470, 400, 470, 397)], 3),
    ("boot", [(140, 397, 140, 412)], 12),
    ("rend", [(370, 397, 370, 412)], 14),
]


def fetch_repos():
    req = urllib.request.Request(
        f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "die-shot"},
    )
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        req.add_header("Authorization", f"Bearer {tok}")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return [x for x in json.load(r) if not x.get("fork")]
    except Exception:
        return None


def ago(days):
    if days <= 0:
        return "today"
    if days == 1:
        return "1 day ago"
    if days < 60:
        return f"{days} days ago"
    return f"{days // 30} months ago"


def stats(repos, today):
    by = {x["name"]: x for x in repos or []}
    out = {}
    for key, names, *_ in BLOCKS:
        stars, last = 0, None
        for n in names:
            r = by.get(n)
            if not r:
                continue
            stars += r["stargazers_count"]
            d = (today - datetime.date.fromisoformat(r["pushed_at"][:10])).days
            last = d if last is None else min(last, d)
        out[key] = (stars, last)
    return out


def font_face(name, weight):
    with open(os.path.join(HERE, "fonts", f"ChakraPetch-{name}.woff2"), "rb") as f:
        b = base64.b64encode(f.read()).decode()
    return (f"@font-face{{font-family:'Chakra Petch';font-weight:{weight};"
            f"src:url(data:font/woff2;base64,{b}) format('woff2')}}")


def t(x, y, s, cls, anchor="start"):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return f'<text x="{x:g}" y="{y:g}" class="{cls}"{a}>{escape(s)}</text>'


def r(x, y, w, h, fill, stroke=None, so=1.0, sw=0.6, extra=""):
    s = f' stroke="{stroke}" stroke-opacity="{so:g}" stroke-width="{sw:g}"' if stroke else ""
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{fill}"{s}{extra}/>'


# ---- building blocks of a die shot -----------------------------------------

def sram(x, y, w, h, hue):
    """An SRAM macro: bitcell array, row decoder on the left, sense amps below."""
    edge = f"hsl({hue},20%,52%)"
    return [
        r(x, y, w, h, f"hsl({hue},16%,14%)", edge, .55),
        r(x + 5, y + 1, w - 6, h - 6, "url(#bits)"),
        r(x + 1, y + 1, 3, h - 2, "url(#dec)"),
        r(x + 5, y + h - 4, w - 6, 3, "url(#amp)"),
    ]


def logic(x, y, w, h, hue, light=20, pat="cellsA"):
    return [
        r(x, y, w, h, f"hsl({hue},18%,{light}%)", f"hsl({hue},22%,48%)", .5),
        r(x, y, w, h, f"url(#{pat})"),
    ]


def fingers(x, y, w, h, hue, step=2):
    """Power device: long parallel fingers, as in converters and LDOs."""
    o = [r(x, y, w, h, f"hsl({hue},20%,17%)", f"hsl({hue},25%,50%)", .6)]
    i = x + 2
    while i < x + w - 1:
        o.append(f'<line x1="{i:g}" y1="{y + 2:g}" x2="{i:g}" y2="{y + h - 2:g}" stroke="hsl({hue},22%,46%)" stroke-opacity=".55" stroke-width=".7"/>')
        i += step
    return o


def cpu(x, y, hue):
    o = []
    for i in range(2):  # big cores: L1 on top, vector unit, logic
        cx, cy, cw, ch = x + 12 + i * 76, y + 34, 70, 100
        o += logic(cx, cy, cw, ch, hue, 21)
        o += sram(cx + 4, cy + 4, cw - 8, 20, hue)
        o += logic(cx + 4, cy + 28, 30, 30, hue, 25, "cellsB")
        o += sram(cx + 38, cy + 28, 28, 30, hue)
        o.append(t(cx + cw / 2, cy + ch - 8, f"BIG {i}", "tiny", "middle"))
    for i in range(6):  # little cores
        cx, cy = x + 168 + (i % 3) * 42, y + 34 + (i // 3) * 51
        o += logic(cx, cy, 37, 47, hue, 20, "cellsB")
        o += sram(cx + 3, cy + 3, 31, 12, hue)
        o.append(t(cx + 18.5, cy + 40, f"LT{i}", "tiny", "middle"))
    for i in range(4):  # shared cache, four slices
        o += sram(x + 12 + i * 70, y + 142, 66, 30, hue)
        o.append(r(x + 37 + i * 70, y + 151, 16, 10, "#16151c", extra=' opacity=".85"'))
        o.append(t(x + 45 + i * 70, y + 159, f"L3.{i}", "tiny", "middle"))
    return o


def gpu(x, y, hue):
    o = []
    for i in range(12):
        cx, cy = x + 12 + (i % 4) * 57, y + 34 + (i // 4) * 40
        o += logic(cx, cy, 52, 36, hue, 20, "cellsA" if i % 2 else "cellsB")
        o += sram(cx + 3, cy + 3, 18, 30, hue)
        o.append(t(cx + 37, cy + 21, f"SC{i}", "tiny", "middle"))
    o += logic(x + 12, y + 156, 110, 18, hue, 24, "cellsB")
    o.append(t(x + 67, y + 168, "TEXTURE", "tiny", "middle"))
    o += sram(x + 126, y + 156, 112, 18, hue)
    return o


def dsp(x, y, hue):
    o = []
    for i in range(2):
        cx = x + 12 + i * 60
        o += logic(cx, y + 30, 56, 34, hue, 21)
        for k in range(4):  # MAC lanes
            o.append(r(cx + 4 + k * 13, y + 34, 10, 26, "url(#mac)", f"hsl({hue},22%,50%)", .45))
        o.append(r(cx + 14, y + 42, 28, 10, "#16151c", extra=' opacity=".85"'))
        o.append(t(cx + 28, y + 50, f"VEC{i}", "tiny", "middle"))
    o += sram(x + 12, y + 68, 116, 22, hue)
    o.append(r(x + 56, y + 74, 28, 10, "#16151c", extra=' opacity=".85"'))
    o.append(t(x + 70, y + 82, "TCM", "tiny", "middle"))
    return o


def pmic(x, y, hue):
    o = []
    for i in range(4):
        o += fingers(x + 12 + i * 30, y + 37, 26, 18, hue)
    return o


def fabric(x, y, w, hue):
    o = []
    for k in range(8):  # crossbar lanes
        yy = y + 30 + k * 3
        o.append(f'<line x1="{x + 10}" y1="{yy}" x2="{x + w - 10}" y2="{yy}" stroke="hsl({hue},22%,48%)" stroke-opacity=".5" stroke-width=".8"/>')
    for i in range(7):  # NoC switches
        o += logic(x + 22 + i * 56, y + 26, 22, 30, hue, 25, "cellsB")
        o.append(r(x + 24 + i * 56, y + 36, 18, 10, "#16151c", extra=' opacity=".85"'))
        o.append(t(x + 33 + i * 56, y + 44, f"N{i}", "tiny", "middle"))
    o += fingers(x + 2, y + 24, 6, 34, hue)  # memory PHY at each end
    o += fingers(x + w - 8, y + 24, 6, 34, hue)
    return o


def pmu(x, y, hue):
    o = fingers(x + 12, y + 40, 40, 22, hue, 2.5)
    o += sram(x + 56, y + 40, 30, 22, hue)
    for i in range(3):  # thermal sensors
        o.append(f'<rect x="{x + 92 + i * 11}" y="{y + 47}" width="7" height="7" fill="none" stroke="hsl({hue},30%,60%)" stroke-opacity=".7" stroke-width=".7"/>')
    return o


def io(x, y, hue):
    o = []
    for i in range(4):  # PHY lanes
        o += fingers(x + 12 + i * 29, y + 30, 25, 58, hue, 1.8)
        o += logic(x + 12 + i * 29, y + 92, 25, 16, hue, 22, "cellsB")
        o.append(t(x + 24.5 + i * 29, y + 122, f"PHY{i}", "tiny", "middle"))
    return o


def boot(x, y, hue):
    o = [r(x + 12, y + 28, 120, 26, f"hsl({hue},16%,14%)", f"hsl({hue},22%,50%)", .55),
         r(x + 14, y + 30, 116, 22, "url(#rom)")]
    for i in range(16):  # fuses
        o.append(f'<circle cx="{x + 142 + (i % 8) * 6.5}" cy="{y + 34 + (i // 8) * 10}" r="1.4" fill="hsl({hue},25%,58%)" fill-opacity=".7"/>')
    return o


def render_engine(x, y, hue):
    o = []
    for i, name in enumerate(["FETCH", "RASTER", "SHADE", "BLEND"]):
        cx = x + 12 + i * 81
        o += logic(cx, y + 28, 75, 26, hue, 21, "cellsA" if i % 2 else "cellsB")
        o.append(t(cx + 37.5, y + 44, name, "tiny", "middle"))
        if i < 3:
            o.append(f'<path d="M{cx + 76} {y + 41}h4" stroke="hsl({hue},30%,60%)" stroke-width="1"/>')
    return o


def spiral(x, y, size, turns, color):
    """A square spiral inductor, outside in."""
    pts, s, cx, cy = [], size, x, y
    for _ in range(turns):
        pts += [(cx, cy), (cx + s, cy), (cx + s, cy + s), (cx + 2.4, cy + s), (cx + 2.4, cy + 2.4)]
        cx, cy, s = cx + 2.4, cy + 2.4, s - 4.8
    d = "M" + " L".join(f"{a:.1f} {b:.1f}" for a, b in pts)
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.1" stroke-opacity=".85"/>'


def analog_row(x, y):
    hue, o = 40, []
    for i in range(2):  # PLLs
        px = x + i * 74
        o.append(r(px, y, 68, 20, "hsl(40,14%,15%)", "hsl(40,25%,48%)", .6))
        o.append(spiral(px + 2, y + 2, 16, 3, "#b89a5c"))
        o += logic(px + 22, y + 3, 20, 14, hue, 20, "cellsB")
        o.append(t(px + 55, y + 13, f"PLL{i}", "tiny", "middle"))
    bx = x + 148
    o.append(r(bx, y, 56, 20, "hsl(40,14%,15%)", "hsl(40,25%,48%)", .6))
    for i in range(3):  # matched transistor pairs
        o.append(r(bx + 3 + i * 8, y + 4, 6, 12, "url(#mac)", "hsl(40,25%,50%)", .5))
    o.append(t(bx + 42, y + 13, "BGR", "tiny", "middle"))
    tx = bx + 62
    o.append(r(tx, y, 56, 20, "hsl(40,14%,15%)", "hsl(40,25%,48%)", .6))
    for i in range(3):
        o.append(f'<rect x="{tx + 4 + i * 6}" y="{y + 6}" width="4" height="8" fill="none" stroke="hsl(40,30%,58%)" stroke-opacity=".7" stroke-width=".6"/>')
    o.append(t(tx + 42, y + 13, "TSENS", "tiny", "middle"))
    return o


INSIDES = {"cpu": cpu, "gpu": gpu, "dsp": dsp, "pmic": pmic, "pmu": pmu,
           "io": io, "boot": boot, "rend": render_engine}


def route(runs, n, on, hue):
    o = []
    for x1, y1, x2, y2 in runs:
        vert = x1 == x2
        for i in range(n):
            d = (i - (n - 1) / 2) * 2.6
            a = (x1 + d, y1, x2 + d, y2) if vert else (x1, y1 + d, x2, y2 + d)
            o.append(f'<line x1="{a[0]:g}" y1="{a[1]:g}" x2="{a[2]:g}" y2="{a[3]:g}" stroke="#8a7350" stroke-opacity=".55" stroke-width=".8"/>')
        if on:
            o.append(f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" class="data" stroke="hsl({hue},35%,72%)"/>')
    return o


def render(repos, today):
    st = stats(repos, today)
    rev = (today - JOINED).days
    on = {k: (v[1] is not None and v[1] <= ACTIVE_DAYS) for k, v in st.items()}
    rnd = random.Random(6)

    o = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        "<defs>",
        # standard cell rows, two variants
        '<pattern id="cellsA" width="24" height="5" patternUnits="userSpaceOnUse">'
        '<rect width="24" height="5" fill="#000" fill-opacity=".08"/>'
        '<rect x="0" y=".5" width="5" height="4" fill="#fff" fill-opacity=".06"/><rect x="6" y=".5" width="3" height="4" fill="#fff" fill-opacity=".1"/>'
        '<rect x="10" y=".5" width="7" height="4" fill="#fff" fill-opacity=".05"/><rect x="18" y=".5" width="5" height="4" fill="#fff" fill-opacity=".09"/></pattern>',
        '<pattern id="cellsB" width="18" height="4" patternUnits="userSpaceOnUse">'
        '<rect x="0" y=".5" width="4" height="3" fill="#fff" fill-opacity=".09"/><rect x="5" y=".5" width="6" height="3" fill="#fff" fill-opacity=".05"/>'
        '<rect x="12" y=".5" width="2" height="3" fill="#fff" fill-opacity=".12"/><rect x="15" y=".5" width="3" height="3" fill="#fff" fill-opacity=".06"/></pattern>',
        '<pattern id="bits" width="2" height="2" patternUnits="userSpaceOnUse"><rect width="1" height="1" fill="#fff" fill-opacity=".14"/><rect x="1" y="1" width="1" height="1" fill="#fff" fill-opacity=".06"/></pattern>',
        '<pattern id="dec" width="3" height="2" patternUnits="userSpaceOnUse"><rect width="3" height="1" fill="#fff" fill-opacity=".18"/></pattern>',
        '<pattern id="amp" width="2" height="3" patternUnits="userSpaceOnUse"><rect width="1" height="3" fill="#fff" fill-opacity=".18"/></pattern>',
        '<pattern id="mac" width="5" height="5" patternUnits="userSpaceOnUse"><rect width="4" height="4" fill="#fff" fill-opacity=".08"/><rect x="1" y="1" width="2" height="2" fill="#fff" fill-opacity=".1"/></pattern>',
        '<pattern id="rom" width="3" height="3" patternUnits="userSpaceOnUse"><circle cx="1.5" cy="1.5" r=".7" fill="#fff" fill-opacity=".18"/></pattern>',
        '<pattern id="fill" width="30" height="6" patternUnits="userSpaceOnUse"><rect y="1" width="13" height="4" fill="#fff" fill-opacity=".025"/><rect x="15" y="1" width="6" height="4" fill="#fff" fill-opacity=".04"/><rect x="23" y="1" width="6" height="4" fill="#fff" fill-opacity=".02"/></pattern>',
        '<filter id="gate" color-interpolation-filters="sRGB"><feColorMatrix type="saturate" values=".1"/>'
        '<feComponentTransfer><feFuncR type="linear" slope=".78"/><feFuncG type="linear" slope=".78"/><feFuncB type="linear" slope=".82"/></feComponentTransfer></filter>',
        '<linearGradient id="si" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#17171d"/><stop offset=".55" stop-color="#1b1a21"/><stop offset="1" stop-color="#141419"/></linearGradient>',
        '<linearGradient id="sheen" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".045"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>',
        "</defs>",
        "<style>",
        font_face("Regular", 400),
        font_face("SemiBold", 600),
        "text{font-family:'Chakra Petch',sans-serif;fill:#d9d6e0}",
        ".mark{font-size:11px;letter-spacing:3.2px;fill:#a3946c}",
        ".big{font-size:13.5px;font-weight:600;letter-spacing:1.6px}",
        ".role{font-size:9px;letter-spacing:1.6px;fill:#9c99a8}",
        ".st{font-size:9.5px;fill:#bcb9c6}",
        ".tiny{font-size:7px;letter-spacing:1.2px;fill:#8f8b9d}",
        ".gated{font-size:9px;letter-spacing:.8px;fill:#8a8698}",
        ".pwr{animation:pulse 3s ease-in-out infinite}",
        "@keyframes pulse{50%{opacity:.35}}",
        ".data{stroke-width:1.4;stroke-dasharray:3 11;stroke-opacity:.85;animation:flow 1.8s linear infinite}",
        "@keyframes flow{to{stroke-dashoffset:-28}}",
        ".sheen{animation:sweep 10s ease-in-out infinite}",
        "@keyframes sweep{0%{transform:translateX(-900px)}60%,100%{transform:translateX(900px)}}",
        "@media (prefers-reduced-motion:reduce){.pwr,.data,.sheen{animation:none}}",
        "</style>",
        # package, die, seal ring
        f'<rect x="8" y="8" width="{W - 16}" height="{H - 16}" rx="16" fill="#0c0c10" stroke="#24232b"/>',
        f'<rect x="40" y="40" width="{W - 80}" height="{H - 80}" rx="3" fill="url(#si)" stroke="#3b3844"/>',
        f'<rect x="40" y="40" width="{W - 80}" height="{H - 80}" fill="url(#fill)"/>',
        f'<rect x="60" y="60" width="{W - 120}" height="{H - 120}" fill="none" stroke="#4a4552" stroke-opacity=".7" stroke-width=".8"/>',
        f'<rect x="62.5" y="62.5" width="{W - 125}" height="{H - 125}" fill="none" stroke="#4a4552" stroke-opacity=".45" stroke-width=".6"/>',
    ]
    # bond wires from each pad out to a lead finger on the package
    cx0, cy0 = W / 2, H / 2
    for i in range(37):
        px = 58 + i * 20.6
        fx = cx0 + (px - cx0) * 1.035
        for py, fy in ((48, 17), (H - 48, H - 17)):
            o.append(f'<path d="M{px:.1f} {py}Q{(px + fx) / 2:.1f} {(py + fy) / 2 + (3 if fy < py else -3)} {fx:.1f} {fy}" fill="none" stroke="#c9ad6a" stroke-opacity=".5" stroke-width=".6"/>')
            o.append(r(round(fx - 3, 1), fy - 3 if fy < py else fy - 1, 6, 4, "#5e5236", extra=' rx=".6"'))
    for i in range(22):
        py = 69 + i * 19.6
        fy = cy0 + (py - cy0) * 1.035
        for px, fx in ((48, 17), (W - 48, W - 17)):
            o.append(f'<path d="M{px} {py:.1f}Q{(px + fx) / 2 + (3 if fx < px else -3)} {(py + fy) / 2:.1f} {fx} {fy:.1f}" fill="none" stroke="#c9ad6a" stroke-opacity=".5" stroke-width=".6"/>')
            o.append(r(fx - 3 if fx < px else fx - 1, round(fy - 3, 1), 4, 6, "#5e5236", extra=' rx=".6"'))
    # bond pads with ESD cells behind them
    for i in range(37):
        px = 53 + i * 20.6
        for py, ey in ((45, 54), (H - 52, H - 58)):
            o.append(r(px, py, 10, 7, "#8d7c4c", "#c4ae6e", .4, .5))
            o.append(r(px + 2, ey, 6, 3, "#3a3542"))
    for i in range(22):
        py = 64 + i * 19.6
        for px, ex in ((45, 54), (W - 52, W - 58)):
            o.append(r(px, py, 7, 10, "#8d7c4c", "#c4ae6e", .4, .5))
            o.append(r(ex, py + 2, 3, 6, "#3a3542"))
    # alignment marks in the corners
    for cx, cy in ((30, 30), (W - 30, 30), (30, H - 30), (W - 30, H - 30)):
        o.append(f'<path d="M{cx - 6} {cy}h12M{cx} {cy - 6}v12" stroke="#6d6577" stroke-width=".8"/>')
    # scattered decap / filler cells in the gaps
    for _ in range(60):
        fx, fy = rnd.uniform(66, W - 80), rnd.uniform(66, H - 80)
        o.append(r(round(fx), round(fy), rnd.choice([4, 6, 8]), 3, "#fff", extra=' fill-opacity=".035"'))

    o.append(t(70, 80, f"{USER.upper()}  N6-{rev}", "mark"))
    o += analog_row(262, 67)
    o.append(t(W - 70, 80, "OPTIMIZATION IS LIFE", "mark", "end"))

    hue_of = {b[0]: b[8] for b in BLOCKS}
    for key, runs, n in ROUTES:
        o += route(runs, n, on[key], hue_of[key])

    for key, names, label, role, x, y, w, h, hue in BLOCKS:
        stars, last = st[key]
        lit = on[key]
        o.append("<g>" if lit else '<g filter="url(#gate)">')
        o.append(r(x, y, w, h, f"hsl({hue},16%,{19 if lit else 17}%)", f"hsl({hue},20%,{50 if lit else 38}%)", .75, .8))
        o.append(r(x, y, w, h, "url(#cellsA)", extra=' opacity=".6"'))
        if key == "fab":
            o += fabric(x, y, w, hue)
        else:
            o += INSIDES[key](x, y, hue)
        sx = x + 16
        while sx < x + w - 4:
            o.append(f'<line x1="{sx}" y1="{y + 1}" x2="{sx}" y2="{y + h - 1}" stroke="#fff" stroke-opacity=".028" stroke-width="2.2"/>')
            for vy in (y + 3, y + h - 3):
                o.append(f'<rect x="{sx - 1}" y="{vy - 1}" width="2" height="2" fill="#fff" fill-opacity=".12"/>')
            sx += 22
        o.append(t(x + 12, y + 19, label, "big"))
        rx = x + 12 + len(label) * 10.2 + 8
        if h >= 100:
            o.append(t(x + 12, y + h - 22, role, "role"))
        elif w < 150:
            o.append(t(x + 12, y + 32, role, "role"))
        else:
            o.append(t(rx, y + 19, role, "role"))
        bits = []
        if stars:
            bits.append(f"{stars} star{'s' if stars != 1 else ''}")
        if last is not None:
            bits.append(f"pushed {ago(last)}")
        sy = y + h - 8
        if lit:
            o.append(t(x + 12, sy, "  /  ".join(bits), "st"))
            o.append(r(x + w - 18, y + 11, 7, 7, f"hsl({hue},35%,66%)", extra=' class="pwr"'))
        else:
            idle = f"idle {ago(last).replace(' ago', '')}" if last is not None else "idle"
            o.append(t(x + 12, sy, idle, "gated"))
            if w < 150:
                o.append(t(x + w - 10, sy, "CLK GATED", "tiny", "end"))
            else:
                o.append(t(x + w - 24, y + 18, "CLK GATED", "tiny", "end"))
            o.append(r(x + w - 18, y + 11, 7, 7, "none", "#6e6a7c", 1, .9))
        o.append("</g>")

    o.append(f'<g class="sheen"><rect x="40" y="40" width="260" height="{H - 80}" fill="url(#sheen)" transform="skewX(-18)"/></g>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    today = datetime.date.today()
    with open(os.path.join(HERE, "die.svg"), "w") as f:
        f.write(render(fetch_repos(), today))
