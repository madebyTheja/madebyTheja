#!/usr/bin/env python3
"""Render the themed GitHub stats card (assets/generated/stats.svg). Stdlib only.

Aggregates every account listed in profile.json -> theme.accounts (or the
GITHUB_USERNAMES env var, comma separated), so work spread across
@madebyTheja and @Deadmonster-a1 shows up as one signal.

If the GitHub API fails, the previous card is kept instead of being
overwritten with zeros.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timezone

from theme import MONO, ROOT, SANS, esc, font_css, load_profile, write_svg

TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = ROOT / "assets" / "generated" / "stats.svg"


def fetch_json(url: str) -> object:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "madebyTheja-profile"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def collect(accounts: list[str]) -> dict:
    repos_total = stars = followers = 0
    langs: Counter[str] = Counter()
    for user in accounts:
        profile = fetch_json(f"https://api.github.com/users/{user}")
        repos = fetch_json(f"https://api.github.com/users/{user}/repos?per_page=100&type=owner")
        if not isinstance(profile, dict) or not isinstance(repos, list):
            raise ValueError(f"unexpected API response for {user}")
        followers += int(profile.get("followers") or 0)
        for r in repos:
            if r.get("fork"):
                continue
            repos_total += 1
            stars += int(r.get("stargazers_count") or 0)
            if r.get("language") and r.get("name", "").lower() != user.lower():
                langs[str(r["language"])] += 1
    return {
        "accounts": accounts,
        "repos": repos_total,
        "stars": stars,
        "followers": followers,
        "languages": langs.most_common(),
        "synced": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def render(m: dict, t: dict) -> str:
    W, H = 1200, 250
    langs = m["languages"]
    total = sum(n for _, n in langs) or 1
    palette = [t["ember"], t["nova"], t["field"], "#FF6B7A", "#7F1D1D", t["muted"]]
    top = langs[:5]
    rest = total - sum(n for _, n in top)
    if rest:
        top = top + [("Other", rest)]

    metrics = [
        ("PUBLIC REPOS", m["repos"]),
        ("STARS EARNED", m["stars"]),
        ("FOLLOWERS", m["followers"]),
        ("LANGUAGES", len(langs)),
    ]
    cells = []
    for i, (label, value) in enumerate(metrics):
        x = 48 + i * 200
        cells.append(
            f'<text x="{x}" y="104" font-family="{SANS}" font-weight="700" font-size="58" letter-spacing="-2" fill="{t["nova"]}">{value}</text>'
            f'<text x="{x + 2}" y="132" font-family="{MONO}" font-weight="500" font-size="13" letter-spacing="1.6" fill="{t["muted"]}">{label}</text>'
        )

    bar_x, bar_w, y = 860, 292, 66
    segs, legend, cx = [], [], bar_x
    for i, (name, n) in enumerate(top):
        w = bar_w * n / total
        segs.append(f'<rect x="{cx:.1f}" y="{y}" width="{max(w - 3, 2):.1f}" height="12" rx="3" fill="{palette[i % len(palette)]}"/>')
        cx += w
        row, col = divmod(i, 2)
        lx, ly = bar_x + col * 150, y + 44 + row * 28
        pct = round(100 * n / total)
        legend.append(
            f'<rect x="{lx}" y="{ly - 10}" width="10" height="10" rx="2" fill="{palette[i % len(palette)]}"/>'
            f'<text x="{lx + 18}" y="{ly}" font-family="{MONO}" font-weight="500" font-size="13" fill="{t["nova"]}" fill-opacity="0.85">{esc(name)} <tspan fill="{t["muted"]}">{pct}%</tspan></text>'
        )

    who = "  +  ".join(f"@{a}" for a in m["accounts"])
    foot = f"SYNCED {m['synced']}  ·  {who}"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="GitHub stats: {m["repos"]} public repos, {m["stars"]} stars, {m["followers"]} followers, {len(langs)} languages">
  <defs><style>{font_css("sg700", "mono500", "mono700")}</style>
    <pattern id="tone" width="7" height="7" patternUnits="userSpaceOnUse"><circle cx="3.5" cy="3.5" r="1.2" fill="{t["field"]}"/></pattern>
    <linearGradient id="tf" x1="1" x2="0.5"><stop offset="0" stop-color="#fff" stop-opacity="0.22"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
    <mask id="tm"><rect width="{W}" height="{H}" fill="url(#tf)"/></mask>
    <clipPath id="c"><rect width="{W}" height="{H}" rx="18"/></clipPath>
  </defs>
  <g clip-path="url(#c)">
    <rect width="{W}" height="{H}" fill="{t["panel"]}"/>
    <rect width="{W}" height="{H}" fill="url(#tone)" mask="url(#tm)"/>
    <rect width="5" height="64" y="40" fill="{t["ember"]}"/>
    <path d="M{W},0 L{W - 90},0 M{W},0 L{W},90 M{W},0 L{W - 65},65 M{W - 42},0 A42,42 0 0,0 {W},42 M{W - 74},0 A74,74 0 0,0 {W},74" fill="none" stroke="{t["ember"]}" stroke-opacity="0.22" stroke-width="1"/>
    {"".join(cells)}
    <line x1="828" y1="36" x2="828" y2="170" stroke="{t["line"]}"/>
    <text x="{bar_x}" y="50" font-family="{MONO}" font-weight="700" font-size="13" letter-spacing="1.6" fill="{t["ember"]}">LANGUAGES BY REPO</text>
    {"".join(segs)}
    {"".join(legend)}
    <rect y="{H - 46}" width="{W}" height="46" fill="#07070B" fill-opacity="0.9"/>
    <line x1="0" y1="{H - 46}" x2="{W}" y2="{H - 46}" stroke="{t["line"]}"/>
    <circle cx="56" cy="{H - 23}" r="4.5" fill="{t["ember"]}"/>
    <text x="72" y="{H - 18}" font-family="{MONO}" font-weight="500" font-size="13" letter-spacing="1.2" fill="{t["muted"]}">{esc(foot)}</text>
    <text x="{W - 48}" y="{H - 18}" text-anchor="end" font-family="{MONO}" font-weight="700" font-size="13" letter-spacing="1.2" fill="{t["ember"]}">AUTO-SYNC / 12H</text>
  </g>
  <rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="17.5" fill="none" stroke="{t["line"]}" stroke-width="1.5"/>
</svg>
'''


def main() -> None:
    profile = load_profile()
    env = os.environ.get("GITHUB_USERNAMES", "")
    accounts = [a.strip() for a in env.split(",") if a.strip()] or profile["theme"]["accounts"]
    try:
        metrics = collect(accounts)
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        print(f"GitHub API unavailable ({exc}); keeping the previous stats card.")
        sys.exit(0)
    write_svg(OUT, render(metrics, profile["theme"]))
    print(f"Wrote {OUT.relative_to(ROOT)}: {metrics}")


if __name__ == "__main__":
    main()
