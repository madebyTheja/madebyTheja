#!/usr/bin/env python3
"""Build the clean Black & Red Spider-Man hero banner and project cards from profile.json."""

from __future__ import annotations

import math

from theme import MONO, ROOT, SANS, esc, font_css, load_profile, mono_width, wrap, write_svg


# ───────────────────────────── hero ─────────────────────────────

def spider_web(t: dict, cx: float, cy: float) -> str:
    """Restrained architectural spider-web with a sharp black & red emblem."""
    angles = list(range(0, 360, 24))
    max_r = 290.0
    spokes = [
        f'<line x1="{cx}" y1="{cy}" x2="{cx + max_r * math.cos(math.radians(a)):.1f}" '
        f'y2="{cy + max_r * math.sin(math.radians(a)):.1f}" '
        f'stroke="{t["red"]}" stroke-opacity="0.20" stroke-width="1"/>'
        for a in angles
    ]

    rings = []
    for idx, r in enumerate([58, 104, 156, 214, 276]):
        segs = []
        op = 0.24 - idx * 0.032
        for i, a1_deg in enumerate(angles):
            a2_deg = angles[(i + 1) % len(angles)]
            a1, a2 = math.radians(a1_deg), math.radians(a2_deg)
            x1, y1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
            x2, y2 = cx + r * math.cos(a2), cy + r * math.sin(a2)
            mid = math.radians(a1_deg + 12)
            sag = r * 0.89
            mx, my = cx + sag * math.cos(mid), cy + sag * math.sin(mid)
            segs.append(f"M{x1:.1f},{y1:.1f} Q{mx:.1f},{my:.1f} {x2:.1f},{y2:.1f}")
        rings.append(
            f'<path d="{" ".join(segs)}" fill="none" stroke="{t["white"]}" '
            f'stroke-opacity="{op:.2f}" stroke-width="0.9"/>'
        )

    crest = f'''
    <circle cx="{cx}" cy="{cy}" r="96" fill="url(#webGlow)"/>
    <circle cx="{cx}" cy="{cy}" r="28" fill="none" stroke="{t["red"]}" stroke-width="1.2">
      <animate attributeName="r" values="26;68" dur="3.4s" repeatCount="indefinite"/>
      <animate attributeName="stroke-opacity" values="0.65;0" dur="3.4s" repeatCount="indefinite"/>
    </circle>
    <g transform="translate({cx},{cy}) scale(1.42)" stroke="{t["red"]}" stroke-width="2.3" stroke-linecap="square" stroke-linejoin="miter" fill="none">
      <polygon points="0,-13 5,-5 0,-1 -5,-5" fill="{t["white"]}" stroke="none"/>
      <polygon points="0,-1 7.5,6 0,16 -7.5,6" fill="{t["red"]}" stroke="none"/>
      <polyline points="-4,-5 -12,-13 -16,-20"/>
      <polyline points="4,-5 12,-13 16,-20"/>
      <polyline points="-5,-1 -15,-5 -20,2"/>
      <polyline points="5,-1 15,-5 20,2"/>
      <polyline points="-5,4 -16,9 -18,18"/>
      <polyline points="5,4 16,9 18,18"/>
      <polyline points="-3,9 -9,18 -11,24"/>
      <polyline points="3,9 9,18 11,24"/>
    </g>'''
    return "\n    ".join(spokes + rings) + crest


def build_hero(p: dict) -> str:
    W, H = 1200, 320
    t, me = p["theme"], p["identity"]
    cx, cy = 948, 160

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(me["name"])} — {esc(me["role"])}">
  <defs>
    <style>
{font_css("sg500", "sg700", "mono500", "mono700")}
      @media (prefers-reduced-motion: reduce){{animate{{display:none}}}}
    </style>
    <clipPath id="frame"><rect width="{W}" height="{H}" rx="16"/></clipPath>
    <radialGradient id="ambient" cx="0.79" cy="0.50" r="0.46">
      <stop offset="0" stop-color="{t["red"]}" stop-opacity="0.22"/>
      <stop offset="0.55" stop-color="{t["red_dim"]}" stop-opacity="0.10"/>
      <stop offset="1" stop-color="{t["space"]}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="webGlow">
      <stop offset="0" stop-color="{t["red"]}" stop-opacity="0.45"/>
      <stop offset="0.5" stop-color="{t["red_dim"]}" stop-opacity="0.12"/>
      <stop offset="1" stop-color="{t["space"]}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="webMaskGrad" x1="0" x2="1">
      <stop offset="0" stop-color="#fff" stop-opacity="0"/>
      <stop offset="0.28" stop-color="#fff" stop-opacity="1"/>
    </linearGradient>
    <mask id="webMask"><rect x="590" width="{W - 590}" height="{H}" fill="url(#webMaskGrad)"/></mask>
  </defs>

  <g clip-path="url(#frame)">
    <rect width="{W}" height="{H}" fill="{t["space"]}"/>
    <rect width="{W}" height="{H}" fill="url(#ambient)"/>

    <g mask="url(#webMask)">
      {spider_web(t, cx, cy)}
    </g>

    <!-- Subtle red accent rule on left edge -->
    <rect x="0" y="54" width="4" height="196" fill="{t["red"]}"/>

    <!-- Quiet eyebrow -->
    <text x="64" y="68" font-family="{MONO}" font-weight="500" font-size="13" letter-spacing="1.6" fill="{t["muted"]}">{esc(me["location"].upper())}  ·  @{esc(me["handle"].upper())}</text>

    <!-- Name with crisp red print offset -->
    <g transform="translate(60, 174)">
      <text x="3.5" y="3.5" font-family="{SANS}" font-weight="700" font-size="116" letter-spacing="-4" fill="{t["red"]}" fill-opacity="0.9">{esc(me["name"])}</text>
      <text x="0" y="0" font-family="{SANS}" font-weight="700" font-size="116" letter-spacing="-4" fill="{t["white"]}">{esc(me["name"])}</text>
    </g>

    <!-- Role + concise summary -->
    <text x="64" y="218" font-family="{SANS}" font-weight="700" font-size="22" fill="{t["white"]}">{esc(me["role"])}</text>
    <text x="64" y="248" font-family="{SANS}" font-weight="500" font-size="17" fill="{t["text"]}">{esc(me["summary"])}</text>

    <!-- Minimal availability line -->
    <circle cx="70" cy="283" r="4" fill="{t["red"]}"/>
    <text x="84" y="288" font-family="{MONO}" font-weight="500" font-size="13" letter-spacing="0.4" fill="{t["muted"]}">{esc(me["availability"])}</text>
  </g>
  <rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="15.5" fill="none" stroke="{t["line"]}" stroke-width="1.5"/>
</svg>
'''


# ───────────────────────────── cards ─────────────────────────────

def glyph(kind: str, colour: str) -> str:
    g = f'fill="none" stroke="{colour}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"'
    if kind == "wave":
        bars = "".join(
            f'<line x1="{x}" y1="{-h}" x2="{x}" y2="{h}"/>'
            for x, h in zip(range(-48, 52, 12), [14, 28, 44, 24, 52, 34, 48, 26, 16])
        )
        return f'<g {g}>{bars}</g>'
    if kind == "book":
        return (
            f'<g {g}><path d="M-58,-30 Q-29,-46 0,-30 Q29,-46 58,-30 V42 Q29,26 0,42 Q-29,26 -58,42 Z"/>'
            f'<line x1="0" y1="-30" x2="0" y2="42"/></g>'
        )
    if kind == "notch":
        return (
            f'<g {g}><rect x="-66" y="-44" width="132" height="88" rx="14" stroke-opacity="0.6"/>'
            f'<rect x="-38" y="-32" width="76" height="22" rx="11"/><circle cx="22" cy="-21" r="4"/></g>'
        )
    if kind == "shield":
        return (
            f'<g {g}><path d="M0,-58 L50,-38 V2 Q50,40 0,62 Q-50,40 -50,2 V-38 Z"/>'
            f'<path d="M-20,4 L-4,20 L24,-12"/></g>'
        )
    if kind == "play":
        return f'<g {g}><circle r="56"/><path d="M-16,-24 L26,0 L-16,24 Z"/></g>'
    if kind == "hex":
        hexes = []
        for hx, hy in [(0, 0), (36, -21), (-36, -21), (0, 42)]:
            pts = " ".join(
                f"{hx + 21 * math.cos(math.radians(a)):.1f},{hy + 21 * math.sin(math.radians(a)):.1f}"
                for a in range(30, 390, 60)
            )
            hexes.append(f'<polygon points="{pts}"/>')
        return f'<g {g}>{"".join(hexes)}</g>'
    return ""


def build_card(p: dict, proj: dict) -> str:
    t = p["theme"]
    cw, ch = 600, 248
    accent_key = proj.get("accent", "white")
    a = t["red"] if accent_key == "red" else t["white"]
    bar_colour = t["red"] if accent_key == "red" else "#3F3F46"
    status = proj["status"].upper()
    live = status == "LIVE"
    sw = mono_width(status, 11.5) * 1.15 + 24

    lines = wrap(proj["tagline"], 52)[:2]
    tag = "".join(
        f'<text x="32" y="{134 + i * 25}" font-family="{SANS}" font-weight="500" font-size="17" fill="{t["text"]}">{esc(l)}</text>'
        for i, l in enumerate(lines)
    )

    chips, x = [], 32
    for s in proj["stack"][:4]:
        w = mono_width(s, 13) + 22
        if x + w > cw - 28:
            break
        chips.append(
            f'<rect x="{x:.1f}" y="176" width="{w:.1f}" height="26" rx="6" fill="{t["space"]}" stroke="{t["line"]}"/>'
            f'<text x="{x + 11:.1f}" y="193.5" font-family="{MONO}" font-weight="500" font-size="13" fill="{t["white"]}" fill-opacity="0.88">{esc(s)}</text>'
        )
        x += w + 8

    if proj.get("repo"):
        short = proj["repo"].replace("https://github.com/", "")
        foot = (
            f'<path d="M34,225 l8,-8 M36,217 h6 v6" fill="none" stroke="{t["red"]}" stroke-width="1.8" stroke-linecap="round"/>'
            f'<text x="50" y="227" font-family="{MONO}" font-weight="500" font-size="12.5" fill="{t["muted"]}">{esc(short)}</text>'
        )
    else:
        foot = f'<text x="32" y="227" font-family="{MONO}" font-weight="500" font-size="12.5" fill="{t["muted"]}">Private repository</text>'

    pill_fill = t["red"] if live else "none"
    pill_stroke = t["red"] if live else t["line"]
    pill_text = t["white"] if live else t["muted"]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cw} {ch}" width="{cw}" height="{ch}" role="img" aria-label="{esc(proj["name"])}: {esc(proj["tagline"])}">
  <defs>
    <style>{font_css("sg500", "sg700", "mono500", "mono700")}</style>
    <clipPath id="c"><rect width="{cw}" height="{ch}" rx="14"/></clipPath>
  </defs>
  <g clip-path="url(#c)">
    <rect width="{cw}" height="{ch}" fill="{t["panel"]}"/>
    <rect x="0" y="0" width="3.5" height="{ch}" fill="{bar_colour}"/>
    <g transform="translate(524, 118)" opacity="0.14">{glyph(proj.get("glyph", ""), a)}</g>

    <text x="32" y="42" font-family="{MONO}" font-weight="500" font-size="12.5" letter-spacing="1.2" fill="{t["muted"]}">{esc(proj["kind"].upper())}</text>
    <rect x="{cw - 28 - sw:.1f}" y="25" width="{sw:.1f}" height="24" rx="12" fill="{pill_fill}" stroke="{pill_stroke}" stroke-width="1.2"/>
    <text x="{cw - 28 - sw / 2:.1f}" y="41" text-anchor="middle" font-family="{MONO}" font-weight="700" font-size="11.5" letter-spacing="1" fill="{pill_text}">{esc(status)}</text>

    <text x="32" y="96" font-family="{SANS}" font-weight="700" font-size="40" letter-spacing="-1.2" fill="{t["white"]}">{esc(proj["name"])}</text>
    {tag}
    {"".join(chips)}
    {foot}
  </g>
  <rect x="0.75" y="0.75" width="{cw - 1.5}" height="{ch - 1.5}" rx="13.5" fill="none" stroke="{t["line"]}" stroke-width="1.5"/>
</svg>
'''


def build_play_card(p: dict) -> str:
    """Crisp clickable Spider-Grid preview card linking to the instant GitHub Pages game."""
    t = p["theme"]
    W, H = 1200, 268
    x0, y0, cell, gap = 46, 30, 62, 8
    sample = ["X", "", "O", "", "X", "", "O", "", "X"]
    cells = []
    for i, mark in enumerate(sample):
        r, c = divmod(i, 3)
        cx = x0 + c * (cell + gap)
        cy = y0 + r * (cell + gap)
        mx, my = cx + cell / 2, cy + cell / 2
        if mark == "X":
            cells.append(
                f'<rect x="{cx}" y="{cy}" width="{cell}" height="{cell}" rx="8" fill="#18080A" stroke="{t["red"]}" stroke-width="1.3"/>'
                f'<path d="M{mx-13:.1f},{my-13:.1f} L{mx+13:.1f},{my+13:.1f} M{mx+13:.1f},{my-13:.1f} L{mx-13:.1f},{my+13:.1f}" '
                f'stroke="{t["red"]}" stroke-width="5" stroke-linecap="square"/>'
            )
        elif mark == "O":
            cells.append(
                f'<rect x="{cx}" y="{cy}" width="{cell}" height="{cell}" rx="8" fill="{t["space"]}" stroke="#3F3F46" stroke-width="1.2"/>'
                f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="14" fill="none" stroke="{t["white"]}" stroke-width="4.5"/>'
            )
        else:
            cells.append(
                f'<rect x="{cx}" y="{cy}" width="{cell}" height="{cell}" rx="8" fill="{t["space"]}" stroke="{t["line"]}" stroke-width="1.2"/>'
            )

    # Diagonal winning line across cells 0 -> 4 -> 8
    sx1, sy1 = x0 + cell / 2, y0 + cell / 2
    sx2, sy2 = x0 + 2 * (cell + gap) + cell / 2, y0 + 2 * (cell + gap) + cell / 2
    strike = (
        f'<line x1="{sx1:.1f}" y1="{sy1:.1f}" x2="{sx2:.1f}" y2="{sy2:.1f}" stroke="{t["red"]}" stroke-width="8" stroke-linecap="round" stroke-opacity="0.4"/>'
        f'<line x1="{sx1:.1f}" y1="{sy1:.1f}" x2="{sx2:.1f}" y2="{sy2:.1f}" stroke="{t["white"]}" stroke-width="2.2" stroke-linecap="round"/>'
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Spider-Grid: instant Tic-Tac-Toe game — play in browser, no sign-in required">
  <defs>
    <style>{font_css("sg500", "sg700", "mono500", "mono700")}</style>
    <clipPath id="c"><rect width="{W}" height="{H}" rx="14"/></clipPath>
    <radialGradient id="pg" cx="0.14" cy="0.5" r="0.4">
      <stop offset="0" stop-color="{t["red"]}" stop-opacity="0.14"/>
      <stop offset="1" stop-color="{t["panel"]}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <g clip-path="url(#c)">
    <rect width="{W}" height="{H}" fill="{t["panel"]}"/>
    <rect width="{W}" height="{H}" fill="url(#pg)"/>
    <rect x="0" y="0" width="3.5" height="{H}" fill="{t["red"]}"/>

    {"".join(cells)}
    {strike}

    <line x1="290" y1="30" x2="290" y2="{H - 30}" stroke="{t["line"]}"/>

    <text x="328" y="64" font-family="{MONO}" font-weight="500" font-size="12.5" letter-spacing="1.4" fill="{t["muted"]}">TIC-TAC-TOE  ·  VS BOT OR 2 PLAYERS</text>
    <text x="328" y="122" font-family="{SANS}" font-weight="700" font-size="46" letter-spacing="-1.4" fill="{t["white"]}">Spider-Grid</text>
    <text x="328" y="158" font-family="{SANS}" font-weight="500" font-size="17.5" fill="{t["text"]}">Instant browser game — no sign-in or issues required.</text>

    <g transform="translate(328, 184)" font-family="{MONO}" font-weight="500" font-size="12.5">
      <rect x="0" y="0" width="124" height="28" rx="6" fill="{t["space"]}" stroke="{t["line"]}"/>
      <text x="62" y="18.5" text-anchor="middle" fill="{t["white"]}">Normal / Hard</text>
      <rect x="134" y="0" width="96" height="28" rx="6" fill="{t["space"]}" stroke="{t["line"]}"/>
      <text x="182" y="18.5" text-anchor="middle" fill="{t["white"]}">Keys 1–9</text>
    </g>

    <!-- Primary CTA Button -->
    <g transform="translate(918, 108)">
      <rect width="234" height="52" rx="10" fill="{t["red"]}"/>
      <text x="117" y="32" text-anchor="middle" font-family="{MONO}" font-weight="700" font-size="14" letter-spacing="1.2" fill="{t["white"]}">PLAY NOW  &#8599;</text>
    </g>
  </g>
  <rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="13.5" fill="none" stroke="{t["line"]}" stroke-width="1.5"/>
</svg>
'''


def main() -> None:
    p = load_profile()
    write_svg(ROOT / "assets" / "hero.svg", build_hero(p))
    write_svg(ROOT / "assets" / "play-card.svg", build_play_card(p))
    for proj in p["projects"]:
        write_svg(ROOT / "assets" / "cards" / f"{proj['slug']}.svg", build_card(p, proj))
    print(f"Built hero + play card + {len(p['projects'])} project cards")


if __name__ == "__main__":
    main()
