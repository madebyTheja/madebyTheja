#!/usr/bin/env python3
"""Generate assets/telemetry.svg from live GitHub REST API metrics."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

USERNAME = os.environ.get("GITHUB_USERNAME", "madebyTheja")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUTPUT_PATH = Path(__file__).resolve().parent.parent / "assets" / "telemetry.svg"


def fetch_json(url: str) -> object:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-stats",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def collect_metrics(username: str) -> dict[str, str]:
    user = fetch_json(f"https://api.github.com/users/{username}")
    repos = fetch_json(
        f"https://api.github.com/users/{username}/repos?per_page=100&type=owner"
    )
    if not isinstance(user, dict):
        user = {}
    if not isinstance(repos, list):
        repos = []

    public_repos = int(user.get("public_repos") or 0)
    followers = int(user.get("followers") or 0)
    total_stars = sum(int(r.get("stargazers_count") or 0) for r in repos if isinstance(r, dict))

    langs = Counter(
        str(r["language"])
        for r in repos
        if isinstance(r, dict) and r.get("language") and not r.get("fork")
    )
    top_lang = langs.most_common(1)[0][0] if langs else "Polyglot"

    return {
        "repos": str(public_repos),
        "stars": str(total_stars),
        "followers": str(followers),
        "top_lang": escape(top_lang[:14]),
        "synced_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def render_svg(metrics: dict[str, str]) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 172" width="1200" height="172" role="img" aria-label="GitHub Stats">
  <style>
    .sans {{ font-family: 'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif; }}
    .mono {{ font-family: 'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
  </style>

  <rect x="3" y="3" width="1194" height="166" rx="10" fill="none" stroke="#00E5FF" stroke-opacity="0.24" stroke-width="1"/>
  <rect x="1" y="1" width="1194" height="166" rx="10" fill="#101016" stroke="#27272A" stroke-width="1.3"/>

  <!-- Public Repos -->
  <g transform="translate(24, 22)">
    <rect x="0" y="0" width="270" height="96" rx="8" fill="#181820" stroke="#27272A"/>
    <rect x="0" y="0" width="270" height="3" rx="1.5" fill="#FF1E38"/>
    <text x="18" y="30" class="mono" font-size="11.5" font-weight="600" fill="#A1A1AA">PUBLIC REPOS</text>
    <text x="18" y="72" class="sans" font-size="34" font-weight="800" fill="#FAFAFA">{metrics["repos"]}</text>
  </g>

  <!-- Stars -->
  <g transform="translate(318, 22)">
    <rect x="0" y="0" width="270" height="96" rx="8" fill="#181820" stroke="#27272A"/>
    <rect x="0" y="0" width="270" height="3" rx="1.5" fill="#FF1E38"/>
    <text x="18" y="30" class="mono" font-size="11.5" font-weight="600" fill="#A1A1AA">STARS</text>
    <text x="18" y="72" class="sans" font-size="34" font-weight="800" fill="#FAFAFA">{metrics["stars"]}</text>
  </g>

  <!-- Followers -->
  <g transform="translate(612, 22)">
    <rect x="0" y="0" width="270" height="96" rx="8" fill="#181820" stroke="#27272A"/>
    <rect x="0" y="0" width="270" height="3" rx="1.5" fill="#00E5FF"/>
    <text x="18" y="30" class="mono" font-size="11.5" font-weight="600" fill="#A1A1AA">FOLLOWERS</text>
    <text x="18" y="72" class="sans" font-size="34" font-weight="800" fill="#FAFAFA">{metrics["followers"]}</text>
  </g>

  <!-- Top Language -->
  <g transform="translate(906, 22)">
    <rect x="0" y="0" width="270" height="96" rx="8" fill="#181820" stroke="#27272A"/>
    <rect x="0" y="0" width="270" height="3" rx="1.5" fill="#00E5FF"/>
    <text x="18" y="30" class="mono" font-size="11.5" font-weight="600" fill="#A1A1AA">TOP LANGUAGE</text>
    <text x="18" y="70" class="sans" font-size="28" font-weight="800" fill="#FAFAFA">{metrics["top_lang"]}</text>
  </g>

  <!-- Simple Footer Sync Line -->
  <text x="24" y="146" class="mono" font-size="11" fill="#71717A">
    @{escape(USERNAME)} · Updated {metrics["synced_at"]}
  </text>
  <text x="1176" y="146" text-anchor="end" class="mono" font-size="11" fill="#52525B">
    Auto-updated via GitHub Actions
  </text>
</svg>
"""


def main() -> None:
    try:
        metrics = collect_metrics(USERNAME)
    except (urllib.error.URLError, TimeoutError, ValueError):
        metrics = {
            "repos": "0",
            "stars": "0",
            "followers": "0",
            "top_lang": "Polyglot",
            "synced_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        }
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(render_svg(metrics), encoding="utf-8")
    print(f"Updated {OUTPUT_PATH} for @{USERNAME}: {metrics}")


if __name__ == "__main__":
    main()
