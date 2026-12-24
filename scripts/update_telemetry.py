#!/usr/bin/env python3
"""Render the clean Black & Red GitHub stats card (assets/generated/stats.svg).

Aggregates every account in profile.json -> theme.accounts. Uses GraphQL for
annual contribution counts when GITHUB_TOKEN is available, and keeps the
previous card on API failure instead of overwriting with zeros.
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


def fetch_json(url: str, payload: dict | None = None) -> object:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "madebyTheja-profile",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_contributions(user: str) -> int:
    if not TOKEN:
        return 0
    query = (
        "query($u:String!){user(login:$u){contributionsCollection{"
        "contributionCalendar{totalContributions}}}}"
    )
    resp = fetch_json("https://api.github.com/graphql", {"query": query, "variables": {"u": user}})
    if isinstance(resp, dict):
        return int(
            resp.get("data", {})
            .get("user", {})
            .get("contributionsCollection", {})
            .get("contributionCalendar", {})
            .get("totalContributions", 0)
        )
    return 0


def collect(accounts: list[str]) -> dict:
    repos_total = contribs_total = followers = stars = 0
    langs: Counter[str] = Counter()
    for user in accounts:
        profile = fetch_json(f"https://api.github.com/users/{user}")
        repos = fetch_json(f"https://api.github.com/users/{user}/repos?per_page=100&type=owner")
        if not isinstance(profile, dict) or not isinstance(repos, list):
            raise ValueError(f"unexpected API response for {user}")
        followers += int(profile.get("followers") or 0)
        try:
            contribs_total += fetch_contributions(user)
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError, TypeError):
            pass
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
        "contribs": contribs_total,
        "stars": stars,
        "followers": followers,
        "languages": langs.most_common(),
        "synced": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }


def render(m: dict, t: dict) -> str:
    W, H = 1200, 196
    langs = m["languages"]
    total = sum(n for _, n in langs) or 1
    palette = [t["red"], t["white"], t["red_soft"], t["red_dim"], "#52525B"]
    if len(langs) > 4:
        top = langs[:3]
        rest = total - sum(n for _, n in top)
        if rest:
            top = top + [("Other", rest)]
    else:
        top = langs

    if m["contribs"] > 0:
        second_metric = ("CONTRIBUTIONS", m["contribs"])
    elif m["stars"] > 0:
        second_metric = ("STARS", m["stars"])
    else:
        second_metric = ("LANGUAGES", len(langs))

    metrics = [
        ("PUBLIC REPOS", m["repos"]),
        second_metric,
        ("FOLLOWERS", m["followers"]),
        ("LANGUAGES", len(langs)),
    ]
    # Avoid duplicating LANGUAGES if contribs == 0 and stars == 0
    if second_metric[0] == "LANGUAGES":
        metrics = [
            ("PUBLIC REPOS", m["repos"]),
            ("STARS", m["stars"]),
            ("FOLLOWERS", m["followers"]),
            ("LANGUAGES", len(langs)),
        ]

    cells = []
    for i, (label, value) in enumerate(metrics):
        x = 44 + i * 192
        cells.append(
            f'<text x="{x}" y="96" font-family="{SANS}" font-weight="700" font-size="50" letter-spacing="-1.6" fill="{t["white"]}">{value}</text>'
            f'<text x="{x + 2}" y="122" font-family="{MONO}" font-weight="500" font-size="12" letter-spacing="1.4" fill="{t["muted"]}">{label}</text>'
        )

    bar_x, bar_w, y = 842, 314, 62
    segs, legend, cx = [], [], bar_x
    for i, (name, n) in enumerate(top):
        w = bar_w * n / total
        segs.append(f'<rect x="{cx:.1f}" y="{y}" width="{max(w - 3, 2):.1f}" height="10" rx="3" fill="{palette[i % len(palette)]}"/>')
        cx += w
        row, col = divmod(i, 2)
        lx, ly = bar_x + col * 158, y + 38 + row * 24
        pct = round(100 * n / total)
        legend.append(
            f'<rect x="{lx}" y="{ly - 9}" width="9" height="9" rx="2" fill="{palette[i % len(palette)]}"/>'
            f'<text x="{lx + 16}" y="{ly}" font-family="{MONO}" font-weight="500" font-size="12.5" fill="{t["white"]}" fill-opacity="0.9">{esc(name)} <tspan fill="{t["muted"]}">{pct}%</tspan></text>'
        )

    who = " + ".join(f"@{a}" for a in m["accounts"])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="GitHub activity for {esc(who)}">
  <defs><style>{font_css("sg700", "mono500", "mono700")}</style>
    <clipPath id="c"><rect width="{W}" height="{H}" rx="14"/></clipPath>
  </defs>
  <g clip-path="url(#c)">
    <rect width="{W}" height="{H}" fill="{t["panel"]}"/>
    <rect x="0" y="0" width="3.5" height="{H}" fill="{t["red"]}"/>
    {"".join(cells)}
    <line x1="806" y1="36" x2="806" y2="146" stroke="{t["line"]}"/>
    <text x="{bar_x}" y="46" font-family="{MONO}" font-weight="700" font-size="12" letter-spacing="1.4" fill="{t["red"]}">LANGUAGES</text>
    {"".join(segs)}
    {"".join(legend)}
    <line x1="44" y1="154" x2="{W - 44}" y2="154" stroke="{t["line"]}"/>
    <text x="44" y="177" font-family="{MONO}" font-weight="500" font-size="11.5" fill="{t["muted"]}">{esc(who)}</text>
    <text x="{W - 44}" y="177" text-anchor="end" font-family="{MONO}" font-weight="500" font-size="11.5" fill="{t["muted"]}">Updated {esc(m["synced"])}</text>
  </g>
  <rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="13.5" fill="none" stroke="{t["line"]}" stroke-width="1.5"/>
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
