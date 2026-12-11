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
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 176" width="1200" height="176" role="img" aria-label="GitHub Overview">
  <style>
    .sans {{ font-family: 'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif; }}
    .mono {{ font-family: 'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
  </style>

  <rect width="1200" height="176" rx="10" fill="#11131A" stroke="#27272A" stroke-width="1.2"/>

  <!-- Metric 1: Public Repositories -->
  <g transform="translate(24, 24)">
    <rect x="0" y="0" width="270" height="98" rx="8" fill="#18181B" stroke="#27272A"/>
    <text x="18" y="28" class="mono" font-size="11.5" font-weight="600" fill="#71717A">PUBLIC REPOSITORIES</text>
    <text x="18" y="72" class="sans" font-size="34" font-weight="700" fill="#FAFAFA">{metrics["repos"]}</text>
  </g>

  <!-- Metric 2: Stars Earned -->
  <g transform="translate(318, 24)">
    <rect x="0" y="0" width="270" height="98" rx="8" fill="#18181B" stroke="#27272A"/>
    <text x="18" y="28" class="mono" font-size="11.5" font-weight="600" fill="#71717A">STARS EARNED</text>
    <text x="18" y="72" class="sans" font-size="34" font-weight="700" fill="#FAFAFA">{metrics["stars"]}</text>
  </g>

  <!-- Metric 3: Followers -->
  <g transform="translate(612, 24)">
    <rect x="0" y="0" width="270" height="98" rx="8" fill="#18181B" stroke="#27272A"/>
    <text x="18" y="28" class="mono" font-size="11.5" font-weight="600" fill="#71717A">FOLLOWERS</text>
    <text x="18" y="72" class="sans" font-size="34" font-weight="700" fill="#FAFAFA">{metrics["followers"]}</text>
  </g>

  <!-- Metric 4: Top Language -->
  <g transform="translate(906, 24)">
    <rect x="0" y="0" width="270" height="98" rx="8" fill="#18181B" stroke="#27272A"/>
    <text x="18" y="28" class="mono" font-size="11.5" font-weight="600" fill="#71717A">TOP LANGUAGE</text>
    <text x="18" y="70" class="sans" font-size="28" font-weight="700" fill="#60A5FA">{metrics["top_lang"]}</text>
  </g>

  <!-- Footer Sync Metadata -->
  <text x="24" y="152" class="mono" font-size="11" fill="#71717A">
    @{escape(USERNAME)} · Updated {metrics["synced_at"]}
  </text>
  <text x="1176" y="152" text-anchor="end" class="mono" font-size="11" fill="#52525B">
    Auto-synced via GitHub Actions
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
