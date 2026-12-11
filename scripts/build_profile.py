#!/usr/bin/env python3
"""Build the hero banner and project cards from profile.json (stdlib only).

    python scripts/build_profile.py

Edit profile.json (projects, links, ticker, colours) and re-run. The
GitHub Action also runs this on every push, so a profile.json edit made on
github.com rebuilds the cards automatically.
"""

from __future__ import annotations

import math
import random

from theme import (
    MONO, ROOT, SANS, SERIF, esc, font_css, load_profile, mono_width, wrap, write_svg,
)

W, H = 1200, 420


# ───────────────────────────── hero ─────────────────────────────

def _spider_emblem(cx: float, cy: float, color: str, accent: str) -> str:
    """Crisp angular Spider-Man emblem anchored at the web core."""
    return f'''<g transform="translate({cx:.1f},{cy:.1f}) scale(1.15)" fill="{color}" stroke="{accent}" stroke-width="1.5" stroke-linecap="square" stroke-linejoin="miter">
      <polygon points="0,-10 3.5,-4 0,-1 -3.5,-4" stroke="none"/>
      <polygon points="0,-1 5,4 0,11 -5,4" stroke="none"/>
      <polyline points="-3,-4 -9,-10 -12,-15" fill="none"/>
      <polyline points="3,-4 9,-10 12,-15" fill="none"/>
      <polyline points="-4,-1 -12,-4 -15,1" fill="none"/>
      <polyline points="4,-1 12,-4 15,1" fill="none"/>
      <polyline points="-4,3 -12,6 -14,13" fill="none"/>
      <polyline points="4,3 12,6 14,13" fill="none"/>
      <polyline points="-2,7 -7,13 -8,17" fill="none"/>
      <polyline points="2,7 7,13 8,17" fill="none"/>
    </g>'''


def gravity_well(t: dict, cx: float, cy: float) -> str:
    rings, radials = [], []
    n = 12
    pts = []
    for i in range(n + 1):
        k = i / n
        rx = 320 * (1 - k) ** 1.25 + 18
        ry = rx * 0.30
        y = cy + 150 * k ** 1.85
        pts.append((rx, ry, y))
        op = 0.14 + 0.45 * k
        rings.append(
            f'<ellipse cx="{cx}" cy="{y:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
            f'fill="none" stroke="{t["ember"]}" stroke-opacity="{op:.2f}" stroke-width="1"/>'
        )
    for a in range(0, 360, 15):
        th = math.radians(a)
        d = " ".join(
            f"{'M' if j == 0 else 'L'}{cx + rx * math.cos(th):.1f},{y + ry * math.sin(th):.1f}"
            for j, (rx, ry, y) in enumerate(pts)
        )
        radials.append(f'<path d="{d}" fill="none" stroke="{t["nova"]}" stroke-opacity="0.13" stroke-width="0.9"/>')
    core_y = pts[-1][2]
    core = f'''
    <circle cx="{cx}" cy="{core_y:.1f}" r="54" fill="url(#coreGlow)"/>
    <circle cx="{cx}" cy="{core_y:.1f}" r="18" fill="none" stroke="{t["ember"]}" stroke-width="1.3">
      <animate attributeName="r" values="14;48" dur="3.0s" repeatCount="indefinite"/>
      <animate attributeName="stroke-opacity" values="0.85;0" dur="3.0s" repeatCount="indefinite"/>
    </circle>
    {_spider_emblem(cx, core_y, t["ember"], t["nova"])}'''
    return "\n    ".join(radials + rings) + core, core_y


def _ellipse_path(cx: float, cy: float, rx: float, ry: float, start_deg: float) -> str:
    """Build an elliptical SVG path starting at start_deg so each ring's t=0 positions are staggered."""
    a0 = math.radians(start_deg)
    a1 = a0 + math.pi
    x0, y0 = cx + rx * math.cos(a0), cy + ry * math.sin(a0)
    x1, y1 = cx + rx * math.cos(a1), cy + ry * math.sin(a1)
    return (
        f"M{x0:.1f},{y0:.1f} "
        f"A{rx},{ry} 0 1,0 {x1:.1f},{y1:.1f} "
        f"A{rx},{ry} 0 1,0 {x0:.1f},{y0:.1f}"
    )


def orbits(t: dict, cx: float, cy: float, names: list[str]) -> str:
    # Keep outermost ring + longest label safely left of the vertical kana pill (x=1121)
    # and stagger start angles so labels never overlap at t=0 or during rotation.
    specs = [(186, 68, 32, 235), (132, 46, 23, 145), (80, 26, 15, 10)]
    # Pair shorter names on the widest ring so max x stays < 1100 at all angles
    by_len = sorted(names, key=len)
    ordered = [by_len[0], by_len[1], by_len[4], by_len[5], by_len[2], by_len[3]] if len(by_len) >= 6 else names
    out = []
    for idx, (rx, ry, dur, start_deg) in enumerate(specs):
        path = _ellipse_path(cx, cy, rx, ry, start_deg)
        out.append(f'<path d="{path}" fill="none" stroke="{t["nova"]}" stroke-opacity="0.22" stroke-width="1" stroke-dasharray="2 6"/>')
        pair = ordered[idx * 2: idx * 2 + 2]
        for j, name in enumerate(pair):
            colour = t["ember"] if (idx + j) % 2 == 0 else t["field"]
            begin = -dur * j / max(len(pair), 1)
            out.append(f'''<g>
      <circle r="4.5" fill="{colour}"/>
      <circle r="9" fill="none" stroke="{colour}" stroke-opacity="0.45"/>
      <text x="13" y="4.5" font-family="{MONO}" font-weight="700" font-size="14" letter-spacing="1" fill="{t["nova"]}" fill-opacity="0.9">{esc(name.upper())}</text>
      <animateMotion dur="{dur}s" begin="{begin:.1f}s" repeatCount="indefinite" path="{path}"/>
    </g>''')
    return "\n    ".join(out)


def focus_lines(t: dict, tx: float, ty: float) -> str:
    """Manga concentration lines (集中線) creeping in from the frame edges."""
    rnd = random.Random(2099)
    lines = []
    for _ in range(120):
        side = rnd.random()
        if side < 0.35:
            x0, y0 = rnd.uniform(0, W), 0
        elif side < 0.7:
            x0, y0 = rnd.uniform(0, W), H
        else:
            x0, y0 = W, rnd.uniform(0, H)
        dx, dy = tx - x0, ty - y0
        dist = math.hypot(dx, dy)
        length = rnd.uniform(30, 120)
        x1, y1 = x0 + dx / dist * length, y0 + dy / dist * length
        w = rnd.uniform(0.6, 2.2)
        lines.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke-width="{w:.2f}"/>')
    return f'<g stroke="{t["nova"]}" stroke-opacity="0.07" stroke-linecap="round">' + "".join(lines) + "</g>"


def ticker(t: dict, items: list[str], y: float) -> str:
    size = 15
    gap = "   //   "
    run = gap.join(items) + gap
    width = mono_width(run, size) + mono_width(" ", size) * 0  # one full cycle
    parts = []
    for rep in range(3):
        parts.append(
            f'<text x="{rep * width:.1f}" y="{y}" font-family="{MONO}" font-weight="500" '
            f'font-size="{size}" letter-spacing="0" fill="{t["muted"]}">{esc(run)}</text>'
        )
    return f'''<g class="ticker" style="animation-duration:{width / 38:.1f}s">
      {"".join(parts)}
    </g>
    <style>@keyframes tick{{from{{transform:translateX(0)}}to{{transform:translateX(-{width:.1f}px)}}}}</style>'''


def build_hero(p: dict) -> str:
    t, me = p["theme"], p["identity"]
    names = [x["name"] for x in p["projects"]]
    wcx, wcy = 830, 118
    well, core_y = gravity_well(t, wcx, wcy)

    roles = []
    n = len(me["rotating"])
    period = 3.2 * n
    for i, role in enumerate(me["rotating"]):
        rw = mono_width(role, 18)
        roles.append(f'''<g class="role" style="animation-delay:{i * 3.2:.1f}s">
        <text x="146" y="0" font-family="{MONO}" font-weight="700" font-size="18" fill="{t["nova"]}">{esc(role)}</text>
        <rect class="caret" x="{148 + rw:.1f}" y="-15" width="9" height="19" fill="{t["ember"]}"/>
      </g>''')
    share = 100 / n

    kana_x = 1146
    vertical = "".join(
        f'<text x="{kana_x}" y="{82 + i * 30}" text-anchor="middle" font-family="{SANS}" font-weight="700" font-size="22" fill="{t["nova"]}" fill-opacity="0.9">{ch}</text>'
        for i, ch in enumerate("ものづくり")
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(me["name"])}: {esc(me["role"])}. Where design meets engineering.">
  <defs>
    <style>
{font_css("sg500", "sg700", "serif", "mono500", "mono700", "jp")}
      .role{{opacity:0;animation:roleCycle {period:.1f}s infinite both}}
      @keyframes roleCycle{{0%{{opacity:0;transform:translateY(8px)}}3%{{opacity:1;transform:none}}{share - 3:.1f}%{{opacity:1;transform:none}}{share:.1f}%,100%{{opacity:0;transform:translateY(-8px)}}}}
      .caret{{animation:blink 1s steps(1) infinite}}
      @keyframes blink{{50%{{opacity:0}}}}
      .ticker{{animation:tick linear infinite}}
      @media (prefers-reduced-motion: reduce){{
        .role,.caret,.ticker{{animation:none}}
        .role:first-of-type{{opacity:1}}
      }}
    </style>
    <clipPath id="frame"><rect width="{W}" height="{H}" rx="18"/></clipPath>
    <radialGradient id="emberWash" cx="{wcx / W:.3f}" cy="{core_y / H:.3f}" r="0.55">
      <stop offset="0" stop-color="{t["ember"]}" stop-opacity="0.30"/>
      <stop offset="0.45" stop-color="{t["ember"]}" stop-opacity="0.06"/>
      <stop offset="1" stop-color="{t["ember"]}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="fieldWash" cx="0.08" cy="0" r="0.7">
      <stop offset="0" stop-color="{t["field"]}" stop-opacity="0.20"/>
      <stop offset="1" stop-color="{t["field"]}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="coreGlow">
      <stop offset="0" stop-color="{t["ember"]}" stop-opacity="0.9"/>
      <stop offset="0.35" stop-color="{t["ember"]}" stop-opacity="0.25"/>
      <stop offset="1" stop-color="{t["ember"]}" stop-opacity="0"/>
    </radialGradient>
    <pattern id="tone" width="7" height="7" patternUnits="userSpaceOnUse">
      <circle cx="3.5" cy="3.5" r="1.25" fill="{t["nova"]}"/>
    </pattern>
    <linearGradient id="toneFade" x1="0" y1="1" x2="0.6" y2="0">
      <stop offset="0" stop-color="#fff" stop-opacity="0.16"/>
      <stop offset="0.55" stop-color="#fff" stop-opacity="0"/>
    </linearGradient>
    <mask id="toneMask"><rect width="{W}" height="{H}" fill="url(#toneFade)"/></mask>
    <linearGradient id="wellFade" x1="0" x2="1">
      <stop offset="0" stop-color="#fff" stop-opacity="0"/>
      <stop offset="0.22" stop-color="#fff" stop-opacity="1"/>
    </linearGradient>
    <mask id="wellMask"><rect x="540" width="{W - 540}" height="{H}" fill="url(#wellFade)"/></mask>
  </defs>

  <g clip-path="url(#frame)">
    <rect width="{W}" height="{H}" fill="{t["space"]}"/>
    <rect width="{W}" height="{H}" fill="url(#fieldWash)"/>
    <rect width="{W}" height="{H}" fill="url(#emberWash)"/>
    <rect width="{W}" height="{H}" fill="url(#tone)" mask="url(#toneMask)"/>
    {focus_lines(t, wcx, core_y)}

    <g mask="url(#wellMask)">
    {well}
    {orbits(t, wcx, core_y - 62, names)}
    </g>

    <!-- status row -->
    <g transform="translate(56,46)">
      <rect width="112" height="30" rx="15" fill="{t["panel"]}" stroke="{t["line"]}"/>
      <circle cx="18" cy="15" r="4.5" fill="{t["ember"]}">
        <animate attributeName="opacity" values="1;0.3;1" dur="2s" repeatCount="indefinite"/>
      </circle>
      <text x="30" y="20" font-family="{MONO}" font-weight="700" font-size="14" letter-spacing="1.5" fill="{t["nova"]}">ONLINE</text>
      <text x="128" y="20" font-family="{MONO}" font-weight="500" font-size="14" letter-spacing="1.2" fill="{t["muted"]}">{esc(me["location"])}  ·  {esc(me["timezone"])}  ·  @{esc(me["handle"].upper())}</text>
    </g>

    <!-- name -->
    <text x="50" y="198" font-family="{SANS}" font-weight="700" font-size="138" letter-spacing="-5" fill="{t["nova"]}">{esc(me["name"])}<tspan dx="14" dy="-78" font-weight="700" font-size="24" letter-spacing="2" fill="{t["ember"]}">{esc(me["kana"])}</tspan></text>

    <text x="58" y="244" font-family="{SANS}" font-weight="500" font-size="24" fill="{t["nova"]}" fill-opacity="0.92">{esc(me["role"])}</text>

    <!-- tagline: design in serif, engineering in mono -->
    <text x="58" y="292" font-size="30" fill="{t["muted"]}"><tspan font-family="{SANS}" font-weight="500" font-size="24">Where </tspan><tspan font-family="{SERIF}" font-style="italic" font-size="34" fill="{t["nova"]}">design</tspan><tspan font-family="{SANS}" font-weight="500" font-size="24"> meets </tspan><tspan font-family="{MONO}" font-weight="700" font-size="24" fill="{t["ember"]}">engineering()</tspan></text>

    <!-- rotating build line -->
    <g transform="translate(58,338)">
      <text x="0" y="0" font-family="{MONO}" font-weight="500" font-size="18" fill="{t["muted"]}">$ building</text>
      <path d="M114,-11 l9,6 l-9,6" fill="none" stroke="{t["ember"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
      {"".join(roles)}
    </g>

    <!-- vertical kana: monozukuri (pill sits above the orbits so labels slide under it) -->
    <rect x="{kana_x - 25}" y="30" width="50" height="232" rx="25" fill="{t["space"]}" fill-opacity="0.92" stroke="{t["line"]}"/>
    <line x1="{kana_x}" y1="44" x2="{kana_x}" y2="58" stroke="{t["ember"]}" stroke-width="2"/>
    {vertical}
    <line x1="{kana_x}" y1="232" x2="{kana_x}" y2="246" stroke="{t["ember"]}" stroke-width="2"/>

    <!-- ticker -->
    <rect y="{H - 46}" width="{W}" height="46" fill="#07070B" fill-opacity="0.92"/>
    <line x1="0" y1="{H - 46}" x2="{W}" y2="{H - 46}" stroke="{t["line"]}"/>
    {ticker(t, me["ticker"], H - 18)}

    <!-- panel crop marks -->
    <g stroke="{t["ember"]}" stroke-width="2.5" fill="none" stroke-linecap="square">
      <path d="M18,38 V18 H38"/><path d="M{W - 38},18 H{W - 18} V38"/>
    </g>
  </g>
  <rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="17.5" fill="none" stroke="{t["line"]}" stroke-width="1.5"/>
</svg>
'''


# ───────────────────────────── cards ─────────────────────────────

def glyph(kind: str, colour: str) -> str:
    g = f'fill="none" stroke="{colour}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"'
    if kind == "wave":
        bars = "".join(
            f'<line x1="{x}" y1="{-h}" x2="{x}" y2="{h}"/>'
            for x, h in zip(range(-66, 70, 12), [10, 22, 38, 56, 30, 64, 44, 64, 30, 56, 38, 22])
        )
        return f'<g {g}><circle r="84" stroke-opacity="0.5"/>{bars}</g>'
    if kind == "book":
        return (f'<g {g}><path d="M-80,-40 Q-40,-62 0,-40 Q40,-62 80,-40 V60 Q40,38 0,60 Q-40,38 -80,60 Z"/>'
                f'<line x1="0" y1="-40" x2="0" y2="60"/><path d="M0,-96 l10,24 l24,10 l-24,10 l-10,24 l-10,-24 l-24,-10 l24,-10 Z"/></g>')
    if kind == "notch":
        return (f'<g {g}><rect x="-96" y="-70" width="192" height="140" rx="18" stroke-opacity="0.45"/>'
                f'<rect x="-58" y="-56" width="116" height="34" rx="17"/><circle cx="34" cy="-39" r="6"/>'
                f'<line x1="-36" y1="-39" x2="10" y2="-39"/></g>')
    if kind == "shield":
        return (f'<g {g}><path d="M0,-88 L72,-60 V0 Q72,58 0,90 Q-72,58 -72,0 V-60 Z"/>'
                f'<path d="M-30,4 L-8,26 L34,-20"/></g>')
    if kind == "play":
        return (f'<g {g}><circle r="84"/><circle r="62" stroke-opacity="0.4"/>'
                f'<path d="M-22,-36 L38,0 L-22,36 Z"/></g>')
    if kind == "hex":
        hexes = []
        for hx, hy in [(0, 0), (52, -30), (-52, -30), (0, 60)]:
            pts = " ".join(f"{hx + 30 * math.cos(math.radians(a)):.1f},{hy + 30 * math.sin(math.radians(a)):.1f}" for a in range(30, 390, 60))
            hexes.append(f'<polygon points="{pts}"/>')
        return f'<g {g}>{"".join(hexes)}<circle cx="0" cy="0" r="6" fill="{colour}"/></g>'
    return ""


def build_card(p: dict, idx: int, proj: dict) -> str:
    t = p["theme"]
    cw, ch = 600, 300
    a = t[proj.get("accent", "ember")]
    status = proj["status"].upper()
    sw = mono_width(status, 12) * 1.12 + 28
    live = status == "LIVE"

    lines = wrap(proj["tagline"], 50)[:2]
    tag = "".join(
        f'<text x="34" y="{164 + i * 27}" font-family="{SANS}" font-weight="500" font-size="19" fill="#C9C9D6">{esc(l)}</text>'
        for i, l in enumerate(lines)
    )

    chips, x = [], 34
    for s in proj["stack"]:
        w = mono_width(s, 14) + 26
        if x + w > cw - 30:
            break
        chips.append(
            f'<rect x="{x:.1f}" y="210" width="{w:.1f}" height="30" rx="15" fill="{t["space"]}" stroke="{t["line"]}"/>'
            f'<text x="{x + 13:.1f}" y="230" font-family="{MONO}" font-weight="500" font-size="14" fill="{t["nova"]}" fill-opacity="0.88">{esc(s)}</text>'
        )
        x += w + 8

    if proj.get("repo"):
        short = proj["repo"].replace("https://github.com/", "")
        foot = (f'<path d="M36,276 l9,-9 M38,267 h7 v7" fill="none" stroke="{a}" stroke-width="2" stroke-linecap="round"/>'
                f'<text x="54" y="279" font-family="{MONO}" font-weight="500" font-size="14" fill="{t["muted"]}">github.com/{esc(short)}</text>')
    else:
        foot = (f'<circle cx="40" cy="274" r="4" fill="{a}"/>'
                f'<text x="54" y="279" font-family="{MONO}" font-weight="500" font-size="14" fill="{t["muted"]}">private repo · in active build</text>')

    pill_fill = a if live else "none"
    pill_text = t["space"] if live else a

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cw + 8} {ch + 8}" width="{cw + 8}" height="{ch + 8}" role="img" aria-label="{esc(proj["name"])}: {esc(proj["tagline"])}">
  <defs>
    <style>{font_css("sg500", "sg700", "mono500", "mono700")}</style>
    <clipPath id="c"><rect width="{cw}" height="{ch}" rx="18"/></clipPath>
    <pattern id="tone" width="7" height="7" patternUnits="userSpaceOnUse"><circle cx="3.5" cy="3.5" r="1.3" fill="{a}"/></pattern>
    <radialGradient id="tf" cx="1" cy="1" r="0.75">
      <stop offset="0" stop-color="#fff" stop-opacity="0.35"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
    </radialGradient>
    <mask id="tm"><rect width="{cw}" height="{ch}" fill="url(#tf)"/></mask>
  </defs>
  <rect x="8" y="8" width="{cw}" height="{ch}" rx="18" fill="{a}" fill-opacity="0.55"/>
  <g clip-path="url(#c)">
    <rect width="{cw}" height="{ch}" fill="{t["panel"]}"/>
    <rect width="{cw}" height="{ch}" fill="url(#tone)" mask="url(#tm)"/>
    <path d="M{cw},0 L{cw - 76},0 M{cw},0 L{cw},76 M{cw},0 L{cw - 56},56 M{cw - 32},0 A32,32 0 0,0 {cw},32 M{cw - 58},0 A58,58 0 0,0 {cw},58" fill="none" stroke="{t["ember"]}" stroke-opacity="0.18" stroke-width="1"/>
    <g transform="translate(486,126)" opacity="0.30">{glyph(proj.get("glyph", ""), a)}</g>
    <rect width="5" height="64" y="28" fill="{a}"/>
    <text x="34" y="52" font-family="{MONO}" font-weight="700" font-size="15" letter-spacing="1.5" fill="{a}">CH.{idx:02d}</text>
    <text x="98" y="52" font-family="{MONO}" font-weight="500" font-size="15" letter-spacing="1.5" fill="{t["muted"]}">/ {esc(proj["kind"])}</text>
    <rect x="{cw - 30 - sw:.1f}" y="32" width="{sw:.1f}" height="28" rx="14" fill="{pill_fill}" stroke="{a}" stroke-width="1.5"/>
    <text x="{cw - 30 - sw / 2:.1f}" y="51" text-anchor="middle" font-family="{MONO}" font-weight="700" font-size="12" letter-spacing="1.4" fill="{pill_text}">{esc(status)}</text>
    <text x="32" y="122" font-family="{SANS}" font-weight="700" font-size="48" letter-spacing="-1.5" fill="{t["nova"]}">{esc(proj["name"])}</text>
    {tag}
    {"".join(chips)}
    {foot}
  </g>
  <rect x="0.75" y="0.75" width="{cw - 1.5}" height="{ch - 1.5}" rx="17.5" fill="none" stroke="{t["line"]}" stroke-width="1.5"/>
</svg>
'''


def main() -> None:
    p = load_profile()
    write_svg(ROOT / "assets" / "hero.svg", build_hero(p))
    for i, proj in enumerate(p["projects"], start=1):
        write_svg(ROOT / "assets" / "cards" / f"{proj['slug']}.svg", build_card(p, i, proj))
    print(f"Built hero + {len(p['projects'])} project cards")


if __name__ == "__main__":
    main()
