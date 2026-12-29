#!/usr/bin/env python3
"""Write die.svg: the profile as the floorplan of a chip.

Every project is a block on the die. A block that saw a push in the last
ACTIVE_DAYS is powered (lit, its LED pulses, data runs on its bus). The rest
are clock gated (dimmed). Standard library only; GITHUB_TOKEN is optional.
"""
import datetime
import json
import os
import urllib.request
from xml.sax.saxutils import escape

USER = "noble6"
JOINED = datetime.date(2023, 10, 21)
ACTIVE_DAYS = 14

# key, repos it reads, label, role, x, y, w, h, hue
BLOCKS = [
    ("cpu", ["toffee_kernel_xiaomi_ruan", "kernel_xiaomi_ruan-modules", "device_xiaomi_ruan-6.6"],
     "TOFFEE", "CPU CLUSTER / LINUX 6.6", 70, 92, 300, 200, 268),
    ("gpu", ["strand-blur"], "STRAND-BLUR", "SHADER ARRAY", 385, 92, 250, 200, 190),
    ("dsp", ["resona", "resona-android"], "RESONA", "AUDIO DSP", 650, 92, 140, 125, 330),
    ("pmic", ["BATman"], "BATMAN", "PMIC", 650, 227, 140, 65, 45),
    ("fab", ["strand"], "STRAND", "MEMORY FABRIC", 70, 307, 420, 68, 160),
    ("pmu", ["ember-radeon"], "EMBER", "POWER / THERMAL", 505, 307, 130, 68, 15),
    ("io", ["canon-universal-driver"], "CANON", "I/O HUB", 650, 307, 140, 143, 210),
    ("boot", ["nura-ruan"], "NURA", "BOOT ROM / MAINLINE", 70, 390, 205, 60, 120),
    ("rend", ["Orange-GameEngine"], "ORANGE", "RENDER ENGINE", 290, 390, 345, 60, 28),
]

# bus segments: (block it belongs to, polyline points)
BUSES = [
    ("cpu", [(220, 292), (220, 307)]),
    ("gpu", [(510, 292), (510, 300), (470, 300), (470, 307)]),
    ("dsp", [(720, 217), (720, 222), (642, 222), (642, 330), (635, 330)]),
    ("pmu", [(490, 341), (505, 341)]),
    ("io", [(635, 365), (650, 365)]),
    ("boot", [(172, 375), (172, 390)]),
    ("rend", [(400, 375), (400, 390)]),
    ("pmic", [(650, 260), (643, 260)]),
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
    """Per block: stars, days since the last push (None if unknown)."""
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


def t(x, y, s, cls, anchor="start"):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return f'<text x="{x}" y="{y}" class="{cls}"{a}>{escape(s)}</text>'


def cpu_cores(x, y, hue, on):
    """Two big cores, six small ones and a shared cache strip."""
    o = []
    f = f"hsl({hue},45%,{30 if on else 18}%)"
    for i in range(2):
        o.append(f'<rect x="{x + 12 + i * 74}" y="{y + 34}" width="66" height="82" rx="3" fill="{f}" stroke="hsl({hue},60%,55%)" stroke-opacity=".5"/>')
        o.append(t(x + 45 + i * 74, y + 80, "BIG", "core", "middle"))
    for i in range(6):
        cx, cy = x + 166 + (i % 3) * 42, y + 34 + (i // 3) * 43
        o.append(f'<rect x="{cx}" y="{cy}" width="36" height="39" rx="2" fill="{f}" stroke="hsl({hue},60%,55%)" stroke-opacity=".4"/>')
    o.append(f'<rect x="{x + 12}" y="{y + 124}" width="276" height="22" rx="2" fill="url(#sram)" stroke="hsl({hue},60%,55%)" stroke-opacity=".35"/>')
    o.append(t(x + 150, y + 139, "SHARED CACHE", "core", "middle"))
    return o


def shader_array(x, y, hue, on):
    o = []
    f = f"hsl({hue},45%,{28 if on else 17}%)"
    for i in range(12):
        cx, cy = x + 12 + (i % 4) * 57, y + 34 + (i // 4) * 38
        o.append(f'<rect x="{cx}" y="{cy}" width="51" height="32" rx="2" fill="{f}" stroke="hsl({hue},60%,55%)" stroke-opacity=".4"/>')
    return o


def render(repos, today):
    st = stats(repos, today)
    total = sum(r["stargazers_count"] for r in repos) if repos else 0
    nrep = len(repos) if repos else 0
    rev = (today - JOINED).days
    W, H = 860, 500
    on = {k: (v[1] is not None and v[1] <= ACTIVE_DAYS) for k, v in st.items()}

    o = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        "<defs>",
        '<pattern id="cells" width="6" height="6" patternUnits="userSpaceOnUse"><path d="M0 0H6M0 3H6" stroke="#fff" stroke-opacity=".05"/><path d="M2 0V3M5 3V6" stroke="#fff" stroke-opacity=".035"/></pattern>',
        '<pattern id="sram" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="4" fill="#1b1d2b"/><rect width="2" height="2" fill="#2c3150"/></pattern>',
        '<linearGradient id="si" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#16161f"/><stop offset=".5" stop-color="#1c1a26"/><stop offset="1" stop-color="#121218"/></linearGradient>',
        '<linearGradient id="sheen" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".07"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>',
        '<filter id="glow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="6"/></filter>',
        "</defs>",
        "<style>",
        "text{font-family:ui-monospace,'JetBrains Mono','Fira Code',Menlo,Consolas,monospace;fill:#d8d4e6;white-space:pre}",
        ".mark{font-size:11px;letter-spacing:3px;fill:#a99f7a}",
        ".big{font-size:13px;font-weight:700;letter-spacing:2px}",
        ".role{font-size:9.5px;letter-spacing:1.5px;fill:#9b97ad}",
        ".st{font-size:9.5px;fill:#b7b3c7}",
        ".core{font-size:8.5px;letter-spacing:2px;fill:#8c88a0}",
        ".gated{font-size:9px;letter-spacing:2px;fill:#6a667a}",
        ".off{opacity:.42}",
        ".led{animation:pulse 2.4s ease-in-out infinite}",
        "@keyframes pulse{50%{opacity:.25}}",
        ".bus{fill:none;stroke-width:2;stroke-dasharray:4 10;animation:flow 1.6s linear infinite}",
        "@keyframes flow{to{stroke-dashoffset:-28}}",
        ".sheen{animation:sweep 9s ease-in-out infinite}",
        "@keyframes sweep{0%{transform:translateX(-900px)}60%,100%{transform:translateX(900px)}}",
        "@media (prefers-reduced-motion:reduce){.led,.bus,.sheen{animation:none}}",
        "</style>",
        # package and die
        f'<rect x="8" y="8" width="{W - 16}" height="{H - 16}" rx="18" fill="#0b0b10" stroke="#25232f"/>',
        f'<rect x="40" y="40" width="{W - 80}" height="{H - 80}" rx="4" fill="url(#si)" stroke="#3a3648"/>',
        f'<rect x="40" y="40" width="{W - 80}" height="{H - 80}" rx="4" fill="url(#cells)"/>',
    ]
    # bond pads around the die edge
    for i in range(37):
        px = 52 + i * 20.6
        o.append(f'<rect x="{px:.1f}" y="46" width="9" height="6" fill="#8a7a45" opacity=".75"/>')
        o.append(f'<rect x="{px:.1f}" y="{H - 52}" width="9" height="6" fill="#8a7a45" opacity=".75"/>')
    for i in range(20):
        py = 60 + i * 19.5
        o.append(f'<rect x="46" y="{py:.1f}" width="6" height="9" fill="#8a7a45" opacity=".75"/>')
        o.append(f'<rect x="{W - 52}" y="{py:.1f}" width="6" height="9" fill="#8a7a45" opacity=".75"/>')
    o.append(t(70, 76, f"{USER.upper()}  N6-{rev}", "mark"))
    o.append(t(W - 70, 76, "OPTIMIZATION IS LIFE", "mark", "end"))

    # buses under the blocks
    for key, pts in BUSES:
        hue = next(b[8] for b in BLOCKS if b[0] == key)
        d = " ".join(f"{x},{y}" for x, y in pts)
        o.append(f'<polyline points="{d}" fill="none" stroke="#3a3648" stroke-width="3"/>')
        if on[key]:
            o.append(f'<polyline points="{d}" class="bus" stroke="hsl({hue},80%,65%)"/>')

    for key, names, label, role, x, y, w, h, hue in BLOCKS:
        stars, last = st[key]
        lit = on[key]
        g = [f'<g class="{"" if lit else "off"}">']
        if lit:
            g.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="hsl({hue},70%,45%)" opacity=".28" filter="url(#glow)"/>')
        g.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="hsl({hue},38%,{17 if lit else 12}%)" stroke="hsl({hue},65%,{60 if lit else 35}%)" stroke-opacity=".8"/>')
        g.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="url(#cells)"/>')
        if key == "cpu":
            g += cpu_cores(x, y, hue, lit)
        if key == "gpu":
            g += shader_array(x, y, hue, lit)
        g.append(t(x + 12, y + 21, label, "big"))
        g.append(f'<circle cx="{x + w - 14}" cy="{y + 16}" r="4" fill="{f"hsl({hue},90%,65%)" if lit else "#3a3648"}" class="{"led" if lit else ""}"/>')
        tall = h >= 100
        if tall:
            g.append(t(x + 12, y + h - 26, role, "role"))
        else:
            g.append(t(x + 12, y + 36, role, "role"))
        bits = []
        if stars:
            bits.append(f"{stars} star{'s' if stars != 1 else ''}")
        if last is not None:
            bits.append(f"pushed {ago(last)}")
        line = " / ".join(bits)
        sy = y + h - 10 if tall else y + 50
        if h < 60:
            sy = y + 50
        if lit:
            g.append(t(x + 12, sy, line, "st"))
        elif w >= 250:
            g.append(t(x + 12, sy, "CLK GATED / " + line, "gated"))
        else:
            g.append(t(x + 12, sy, "CLK GATED", "gated"))
            if last is not None:
                g.append(t(x + 12, sy + 12, f"idle {ago(last).replace(' ago', '')}", "gated"))
        g.append("</g>")
        o += g

    o.append(f'<g class="sheen"><rect x="40" y="40" width="260" height="{H - 80}" fill="url(#sheen)" transform="skewX(-18)"/></g>')
    o.append(t(W / 2, H - 20, f"{nrep} repos  {total} stars  fabbed {JOINED.isoformat()}  rev {rev}", "mark", "middle"))
    o.append("</svg>")
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    today = datetime.date.today()
    with open(os.path.join(here, "die.svg"), "w") as f:
        f.write(render(fetch_repos(), today))
