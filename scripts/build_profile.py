#!/usr/bin/env python3
"""Build the Black & Red Spider-Man hero banner and project cards from profile.json."""

from __future__ import annotations

import math
import random

from theme import (
    MONO, ROOT, SANS, SERIF, esc, font_css, load_profile, mono_width, wrap, write_svg,
)

W, H = 1200, 420


# ───────────────────────────── hero ─────────────────────────────

def spider_web(t: dict, cx: float, cy: float) -> str:
    """Organic radial spider-web with sagging catenary arcs + pulsing spider crest."""
    spokes = []
    angles = list(range(0, 360, 24))
    max_r = 250.0
    for a in angles:
        rad = math.radians(a)
        x2, y2 = cx + max_r * math.cos(rad), cy + max_r * math.sin(rad)
        spokes.append(
            f'<line x1="{cx}" y1="{cy}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{t["ember"]}" stroke-opacity="0.22" stroke-width="1"/>'
        )

    rings = []
    for idx, r in enumerate([52, 92, 138, 188, 240]):
        segs = []
        op = 0.28 - idx * 0.035
        for i, a1_deg in enumerate(angles):
            a2_deg = angles[(i + 1) % len(angles)]
            a1, a2 = math.radians(a1_deg), math.radians(a2_deg)
            x1, y1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
            x2, y2 = cx + r * math.cos(a2), cy + r * math.sin(a2)
            mid = math.radians(a1_deg + 12)
            sag = r * 0.88
            mx, my = cx + sag * math.cos(mid), cy + sag * math.sin(mid)
            segs.append(f"M{x1:.1f},{y1:.1f} Q{mx:.1f},{my:.1f} {x2:.1f},{y2:.1f}")
        rings.append(
            f'<path d="{" ".join(segs)}" fill="none" stroke="{t["nova"]}" stroke-opacity="{op:.2f}" stroke-width="1"/>'
        )

    # Top-right corner accent web
    corner_segs = []
    c_angles = [105, 125, 145, 165, 180]
    for a in c_angles:
        rad = math.radians(a)
        corner_segs.append(f"M{W},{0} L{W + 220 * math.cos(rad):.1f},{220 * math.sin(rad):.1f}")
    for r in [65, 125, 195]:
        for i in range(len(c_angles) - 1):
            a1, a2 = math.radians(c_angles[i]), math.radians(c_angles[i + 1])
            x1, y1 = W + r * math.cos(a1), r * math.sin(a1)
            x2, y2 = W + r * math.cos(a2), r * math.sin(a2)
            mid = math.radians((c_angles[i] + c_angles[i + 1]) / 2)
            mx, my = W + r * 0.88 * math.cos(mid), r * 0.88 * math.sin(mid)
            corner_segs.append(f"M{x1:.1f},{y1:.1f} Q{mx:.1f},{my:.1f} {x2:.1f},{y2:.1f}")
    corner_web = f'<path d="{" ".join(corner_segs)}" fill="none" stroke="{t["ember"]}" stroke-opacity="0.26" stroke-width="1"/>'

    # Pulsing Spider-Sense aura + Custom Angular Black & Red Spider Crest
    crest = f'''
    <circle cx="{cx}" cy="{cy}" r="54" fill="url(#coreGlow)"/>
    <circle cx="{cx}" cy="{cy}" r="22" fill="none" stroke="{t["ember"]}" stroke-width="1.4">
      <animate attributeName="r" values="20;56" dur="2.8s" repeatCount="indefinite"/>
      <animate attributeName="stroke-opacity" values="0.85;0" dur="2.8s" repeatCount="indefinite"/>
    </circle>
    <g transform="translate({cx},{cy}) scale(1.22)" stroke="{t["ember"]}" stroke-width="2.4" stroke-linecap="square" stroke-linejoin="miter" fill="none">
      <polygon points="0,-13 5,-5 0,-1 -5,-5" fill="{t["nova"]}" stroke="none"/>
      <polygon points="0,-1 7.5,6 0,16 -7.5,6" fill="{t["ember"]}" stroke="none"/>
      <polyline points="-4,-5 -12,-13 -16,-20"/>
      <polyline points="4,-5 12,-13 16,-20"/>
      <polyline points="-5,-1 -15,-5 -20,2"/>
      <polyline points="5,-1 15,-5 20,2"/>
      <polyline points="-5,4 -16,9 -18,18"/>
      <polyline points="5,4 16,9 18,18"/>
      <polyline points="-3,9 -9,18 -11,24"/>
      <polyline points="3,9 9,18 11,24"/>
    </g>'''

    return "\n    ".join(spokes + rings) + corner_web + crest


def _ellipse_path(cx: float, cy: float, rx: float, ry: float, start_deg: float) -> str:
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
    specs = [(210, 108, 32, 232), (150, 74, 23, 142), (96, 44, 15, 12)]
    by_len = sorted(names, key=len)
    ordered = [by_len[0], by_len[1], by_len[4], by_len[5], by_len[2], by_len[3]] if len(by_len) >= 6 else names
    out = []
    for idx, (rx, ry, dur, start_deg) in enumerate(specs):
        path = _ellipse_path(cx, cy, rx, ry, start_deg)
        out.append(f'<path d="{path}" fill="none" stroke="{t["ember"]}" stroke-opacity="0.28" stroke-width="1" stroke-dasharray="3 6"/>')
        pair = ordered[idx * 2: idx * 2 + 2]
        for j, name in enumerate(pair):
            colour = t["ember"] if (idx + j) % 2 == 0 else t["nova"]
            begin = -dur * j / max(len(pair), 1)
            out.append(f'''<g>
      <circle r="4.5" fill="{colour}"/>
      <circle r="9" fill="none" stroke="{t["ember"]}" stroke-opacity="0.55"/>
      <text x="13" y="4.5" font-family="{MONO}" font-weight="700" font-size="13.5" letter-spacing="1" fill="{t["nova"]}" fill-opacity="0.92">{esc(name.upper())}</text>
      <animateMotion dur="{dur}s" begin="{begin:.1f}s" repeatCount="indefinite" path="{path}"/>
    </g>''')
    return "\n    ".join(out)


def focus_lines(t: dict, tx: float, ty: float) -> str:
    """Comic action speed-lines converging gently toward the spider crest."""
    rnd = random.Random(1610)
    lines = []
    for _ in range(110):
        side = rnd.random()
        if side < 0.35:
            x0, y0 = rnd.uniform(0, W), 0
        elif side < 0.7:
            x0, y0 = rnd.uniform(0, W), H
        else:
            x0, y0 = W, rnd.uniform(0, H)
        dx, dy = tx - x0, ty - y0
        dist = math.hypot(dx, dy)
        length = rnd.uniform(30, 115)
        x1, y1 = x0 + dx / dist * length, y0 + dy / dist * length
        w = rnd.uniform(0.6, 2.0)
        lines.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke-width="{w:.2f}"/>')
    return f'<g stroke="{t["ember"]}" stroke-opacity="0.10" stroke-linecap="round">' + "".join(lines) + "</g>"


def ticker(t: dict, items: list[str], y: float) -> str:
    size = 14.5
    gap = "   //   "
    run = gap.join(items) + gap
    width = mono_width(run, size)
    parts = [
        f'<text x="{rep * width:.1f}" y="{y}" font-family="{MONO}" font-weight="500" '
        f'font-size="{size}" letter-spacing="0" fill="{t["muted"]}">{esc(run)}</text>'
        for rep in range(3)
    ]
    return f'''<g class="ticker" style="animation-duration:{width / 38:.1f}s">
      {"".join(parts)}
    </g>
    <style>@keyframes tick{{from{{transform:translateX(0)}}to{{transform:translateX(-{width:.1f}px)}}}}</style>'''


def build_hero(p: dict) -> str:
    t, me = p["theme"], p["identity"]
    names = [x["name"] for x in p["projects"]]
    wcx, wcy = 868, 198
    web = spider_web(t, wcx, wcy)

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

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(me["name"])}: {esc(me["role"])}. Black and Red Spider-Man edition.">
  <defs>
    <style>
{font_css("sg500", "sg700", "serif", "mono500", "mono700")}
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
    <radialGradient id="emberWash" cx="{wcx / W:.3f}" cy="{wcy / H:.3f}" r="0.56">
      <stop offset="0" stop-color="{t["ember"]}" stop-opacity="0.34"/>
      <stop offset="0.45" stop-color="{t["crimson"]}" stop-opacity="0.14"/>
      <stop offset="1" stop-color="{t["space"]}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="topWash" cx="0.08" cy="0" r="0.65">
      <stop offset="0" stop-color="{t["ember"]}" stop-opacity="0.16"/>
      <stop offset="1" stop-color="{t["space"]}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="coreGlow">
      <stop offset="0" stop-color="{t["ember"]}" stop-opacity="0.85"/>
      <stop offset="0.4" stop-color="{t["crimson"]}" stop-opacity="0.28"/>
      <stop offset="1" stop-color="{t["space"]}" stop-opacity="0"/>
    </radialGradient>
    <pattern id="tone" width="8" height="8" patternUnits="userSpaceOnUse">
      <circle cx="4" cy="4" r="1.35" fill="{t["ember"]}"/>
    </pattern>
    <linearGradient id="toneFade" x1="0" y1="1" x2="0.65" y2="0">
      <stop offset="0" stop-color="#fff" stop-opacity="0.22"/>
      <stop offset="0.6" stop-color="#fff" stop-opacity="0"/>
    </linearGradient>
    <mask id="toneMask"><rect width="{W}" height="{H}" fill="url(#toneFade)"/></mask>
    <linearGradient id="wellFade" x1="0" x2="1">
      <stop offset="0" stop-color="#fff" stop-opacity="0"/>
      <stop offset="0.20" stop-color="#fff" stop-opacity="1"/>
    </linearGradient>
    <mask id="wellMask"><rect x="520" width="{W - 520}" height="{H}" fill="url(#wellFade)"/></mask>
  </defs>

  <g clip-path="url(#frame)">
    <rect width="{W}" height="{H}" fill="{t["space"]}"/>
    <rect width="{W}" height="{H}" fill="url(#topWash)"/>
    <rect width="{W}" height="{H}" fill="url(#emberWash)"/>
    <rect width="{W}" height="{H}" fill="url(#tone)" mask="url(#toneMask)"/>
    {focus_lines(t, wcx, wcy)}

    <g mask="url(#wellMask)">
    {web}
    {orbits(t, wcx, wcy, names)}
    </g>

    <!-- status row -->
    <g transform="translate(56,46)">
      <rect width="112" height="30" rx="15" fill="{t["panel"]}" stroke="{t["ember"]}" stroke-opacity="0.65"/>
      <circle cx="18" cy="15" r="4.5" fill="{t["ember"]}">
        <animate attributeName="opacity" values="1;0.3;1" dur="2s" repeatCount="indefinite"/>
      </circle>
      <text x="30" y="20" font-family="{MONO}" font-weight="700" font-size="14" letter-spacing="1.5" fill="{t["nova"]}">ONLINE</text>
      <text x="128" y="20" font-family="{MONO}" font-weight="500" font-size="14" letter-spacing="1.2" fill="{t["muted"]}">{esc(me["location"])}  ·  {esc(me["timezone"])}  ·  @{esc(me["handle"].upper())}</text>
    </g>

    <!-- name with crisp red Spider-Man comic ink offset -->
    <g transform="translate(50,198)">
      <text x="4" y="4" font-family="{SANS}" font-weight="700" font-size="138" letter-spacing="-5" fill="{t["ember"]}" fill-opacity="0.88">{esc(me["name"])}</text>
      <text x="0" y="0" font-family="{SANS}" font-weight="700" font-size="138" letter-spacing="-5" fill="{t["nova"]}">{esc(me["name"])}</text>
    </g>

    <!-- crimson Spider-Man badge next to name -->
    <rect x="448" y="100" width="110" height="26" rx="4" fill="{t["ember"]}"/>
    <text x="503" y="118" text-anchor="middle" font-family="{MONO}" font-weight="700" font-size="12" letter-spacing="1.4" fill="{t["nova"]}">{esc(me["badge"])}</text>

    <text x="58" y="244" font-family="{SANS}" font-weight="500" font-size="24" fill="{t["nova"]}" fill-opacity="0.94">{esc(me["role"])}</text>

    <!-- tagline: design in serif, engineering in crimson mono -->
    <text x="58" y="292" font-size="30" fill="{t["muted"]}"><tspan font-family="{SANS}" font-weight="500" font-size="24">Where </tspan><tspan font-family="{SERIF}" font-style="italic" font-size="34" fill="{t["nova"]}">design</tspan><tspan font-family="{SANS}" font-weight="500" font-size="24"> meets </tspan><tspan font-family="{MONO}" font-weight="700" font-size="24" fill="{t["ember"]}">engineering()</tspan></text>

    <!-- rotating build line -->
    <g transform="translate(58,338)">
      <text x="0" y="0" font-family="{MONO}" font-weight="500" font-size="18" fill="{t["muted"]}">$ building</text>
      <path d="M114,-11 l9,6 l-9,6" fill="none" stroke="{t["ember"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
      {"".join(roles)}
    </g>

    <!-- bottom ticker -->
    <rect y="{H - 46}" width="{W}" height="46" fill="#040406" fill-opacity="0.94"/>
    <line x1="0" y1="{H - 46}" x2="{W}" y2="{H - 46}" stroke="{t["ember"]}" stroke-opacity="0.55"/>
    {ticker(t, me["ticker"], H - 18)}

    <!-- crimson comic crop marks -->
    <g stroke="{t["ember"]}" stroke-width="2.8" fill="none" stroke-linecap="square">
      <path d="M18,38 V18 H38"/><path d="M{W - 38},18 H{W - 18} V38"/>
    </g>
  </g>
  <rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="17.5" fill="none" stroke="{t["ember"]}" stroke-opacity="0.45" stroke-width="1.5"/>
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
        f'<text x="34" y="{164 + i * 27}" font-family="{SANS}" font-weight="500" font-size="19" fill="#E4E4E7">{esc(l)}</text>'
        for i, l in enumerate(lines)
    )

    chips, x = [], 34
    for s in proj["stack"]:
        w = mono_width(s, 14) + 26
        if x + w > cw - 30:
            break
        chips.append(
            f'<rect x="{x:.1f}" y="210" width="{w:.1f}" height="30" rx="15" fill="{t["space"]}" stroke="{t["line"]}"/>'
            f'<text x="{x + 13:.1f}" y="230" font-family="{MONO}" font-weight="500" font-size="14" fill="{t["nova"]}" fill-opacity="0.90">{esc(s)}</text>'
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

    # Subtle Spider-Web corner lines in top-right
    corner_web = (
        f'<path d="M{cw},0 L{cw - 56},0 M{cw},0 L{cw},56 M{cw},0 L{cw - 42},42 '
        f'M{cw - 32},0 A32,32 0 0,0 {cw},32 M{cw - 48},0 A48,48 0 0,0 {cw},48" '
        f'fill="none" stroke="{t["ember"]}" stroke-opacity="0.22" stroke-width="1"/>'
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cw + 8} {ch + 8}" width="{cw + 8}" height="{ch + 8}" role="img" aria-label="{esc(proj["name"])}: {esc(proj["tagline"])}">
  <defs>
    <style>{font_css("sg500", "sg700", "mono500", "mono700")}</style>
    <clipPath id="c"><rect width="{cw}" height="{ch}" rx="18"/></clipPath>
    <pattern id="tone" width="7" height="7" patternUnits="userSpaceOnUse"><circle cx="3.5" cy="3.5" r="1.3" fill="{t["ember"]}"/></pattern>
    <radialGradient id="tf" cx="1" cy="1" r="0.75">
      <stop offset="0" stop-color="#fff" stop-opacity="0.32"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
    </radialGradient>
    <mask id="tm"><rect width="{cw}" height="{ch}" fill="url(#tf)"/></mask>
  </defs>
  <rect x="8" y="8" width="{cw}" height="{ch}" rx="18" fill="{a}" fill-opacity="0.55"/>
  <g clip-path="url(#c)">
    <rect width="{cw}" height="{ch}" fill="{t["panel"]}"/>
    <rect width="{cw}" height="{ch}" fill="url(#tone)" mask="url(#tm)"/>
    {corner_web}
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
