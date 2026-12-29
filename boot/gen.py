#!/usr/bin/env python3
"""Write boot.svg: the profile as a kernel boot log, with live numbers.

Standard library only. Reads GITHUB_TOKEN if set (higher API limits); falls
back to the numbers below when the API can't be reached, so it always works.
"""
import datetime
import json
import os
import urllib.request
from xml.sax.saxutils import escape

USER = "noble6"
JOINED = datetime.date(2023, 10, 21)

# name on GitHub, driver name in the log, what it says when it probes
DRIVERS = [
    ("toffee_kernel_xiaomi_ruan", "toffee", "Linux 6.6 for ruan, KernelSU Next, SUSFS, AutoFDO"),
    ("strand", "strand", "memory and smoothness engine registered"),
    ("strand-blur", "strand-blur", "SurfaceFlinger blur that reuses its work"),
    ("resona", "resona", "spatial audio for PipeWire and Android"),
    ("canon-universal-driver", "canon", "164 PIXMA/MAXIFY models, no binary blobs"),
    ("ember-radeon", "ember", "Radeon control center, GCN to RDNA 4"),
    ("nura-ruan", "nura", "mainline Linux on a tablet, postmarketOS"),
    ("Orange-GameEngine", "orange", "game engine, optimization is a lost art"),
    ("BATman", "batman", "battery monitor for Arch"),
]

FALLBACK_STARS = {"resona": 11, "canon-universal-driver": 8, "Orange-GameEngine": 9}


def fetch_repos():
    req = urllib.request.Request(
        f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "boot-log"},
    )
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        req.add_header("Authorization", f"Bearer {tok}")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return [x for x in json.load(r) if not x.get("fork")]
    except Exception:
        return None


def build_lines(today):
    repos = fetch_repos()
    if repos is not None:
        stars = {x["name"]: x["stargazers_count"] for x in repos}
        nrepos = len(repos)
        total = sum(stars.values())
    else:
        stars, nrepos, total = FALLBACK_STARS, 49, sum(FALLBACK_STARS.values())
    up = (today - JOINED).days

    # (timestamp, level, text). level: "", "ok", "warn"
    L = [
        (0.0, "", f"Booting Linux on physical CPU {USER}"),
        (0.0, "", "Machine model: just a dumb with a computer"),
        (0.0, "", "Kernel command line: optimization=life sleep=optional coffee=on"),
        (0.000731, "", f"Memory: {nrepos} repos available, {total} stars reserved"),
    ]
    t = 0.104512
    for repo, drv, what in DRIVERS:
        s = stars.get(repo, 0)
        tail = f" [{s} star{'s' if s != 1 else ''}]" if s else ""
        L.append((t, "ok", f"{drv}: {what}{tail}"))
        t += 0.071337
    L += [
        (t + 0.04, "warn", "sleep: deferred probe pending"),
        (t + 0.09, "", "Deadsec_V8: still in progress, see you at the next boot"),
        (t + 0.21, "", f"uptime: {up} days since {JOINED.isoformat()}"),
        (t + 0.33, "", "Run /init as init process"),
    ]
    return L


def render(lines):
    lh, pad, top = 22, 24, 52
    h = top + lh * (len(lines) + 2) + pad
    w = 860
    step = 0.32
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        "<style>",
        "text{font-family:ui-monospace,'JetBrains Mono','Fira Code',Menlo,Consolas,monospace;font-size:14px;fill:#c9d1d9;white-space:pre}",
        ".ts{fill:#6e7681}.ok{fill:#7ee787}.warn{fill:#e3b341}.dim{fill:#8b949e}.p{fill:#79c0ff}",
        ".l{opacity:0;animation:in .01s linear forwards}",
        "@keyframes in{to{opacity:1}}",
        ".cur{animation:blink 1s steps(1) infinite}",
        "@keyframes blink{50%{opacity:0}}",
        "@media (prefers-reduced-motion:reduce){.l{animation:none;opacity:1}.cur{animation:none}}",
        "</style>",
        f'<rect width="{w}" height="{h}" rx="10" fill="#0d1117" stroke="#30363d"/>',
        '<circle cx="22" cy="20" r="6" fill="#ff5f56"/><circle cx="42" cy="20" r="6" fill="#ffbd2e"/><circle cx="62" cy="20" r="6" fill="#27c93f"/>',
        f'<text x="{w/2}" y="25" text-anchor="middle" class="dim">dmesg | {USER}</text>',
    ]
    y = top
    for i, (ts, lvl, msg) in enumerate(lines):
        d = f"{i * step:.2f}s"
        cls = f' class="{lvl}"' if lvl else ""
        out.append(
            f'<text x="{pad}" y="{y}" class="l" style="animation-delay:{d}">'
            f'<tspan class="ts">[{ts:12.6f}]</tspan> <tspan{cls}>{escape(msg)}</tspan></text>'
        )
        y += lh
    y += lh
    d = f"{len(lines) * step + 0.4:.2f}s"
    out.append(
        f'<g class="l" style="animation-delay:{d}"><text x="{pad}" y="{y}">'
        f'<tspan class="p">{USER} login:</tspan> </text>'
        f'<rect class="cur" x="{pad + 8.45 * (len(USER) + 8)}" y="{y - 13}" width="8" height="16" fill="#c9d1d9"/></g>'
    )
    out.append("</svg>")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "boot.svg"), "w") as f:
        f.write(render(build_lines(datetime.date.today())))
