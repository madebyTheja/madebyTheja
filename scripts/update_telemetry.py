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
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 184" width="1200" height="184" role="img" aria-label="GitHub Overview - Spidy Crimson Theme">
  <defs>
    <linearGradient id="ovBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#19080B"/>
      <stop offset="100%" stop-color="#0A0A0D"/>
    </linearGradient>
  </defs>
  <style>
    .sans {{ font-family: 'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif; }}
    .mono {{ font-family: 'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
  </style>

  <rect width="1200" height="184" rx="10" fill="url(#ovBg)" stroke="#7F1D1D" stroke-width="1.3"/>

  <!-- Subtle Spider-Web Corner Accent -->
  <path d="M 1200 0 L 1140 0 M 1200 0 L 1200 60 M 1200 0 L 1158 42 M 1164 0 A 36 36 0 0 0 1200 36"
        fill="none" stroke="#EF4444" stroke-opacity="0.22" stroke-width="1"/>

  <!-- Metric 1: Public Repositories -->
  <g transform="translate(24, 24)">
    <rect x="0" y="0" width="270" height="102" rx="8" fill="#0B0B0E" stroke="#3F3F46"/>
    <rect x="0" y="0" width="4" height="102" rx="2" fill="#EF4444"/>
    <text x="20" y="30" class="mono" font-size="11.5" font-weight="600" fill="#A19494">PUBLIC REPOSITORIES</text>
    <text x="20" y="76" class="sans" font-size="36" font-weight="800" fill="#FAFAFA">{metrics["repos"]}</text>
  </g>

  <!-- Metric 2: Stars Earned -->
  <g transform="translate(318, 24)">
    <rect x="0" y="0" width="270" height="102" rx="8" fill="#0B0B0E" stroke="#3F3F46"/>
    <rect x="0" y="0" width="4" height="102" rx="2" fill="#DC2626"/>
    <text x="20" y="30" class="mono" font-size="11.5" font-weight="600" fill="#A19494">STARS EARNED</text>
    <text x="20" y="76" class="sans" font-size="36" font-weight="800" fill="#FAFAFA">{metrics["stars"]}</text>
  </g>

  <!-- Metric 3: Followers -->
  <g transform="translate(612, 24)">
    <rect x="0" y="0" width="270" height="102" rx="8" fill="#0B0B0E" stroke="#3F3F46"/>
    <rect x="0" y="0" width="4" height="102" rx="2" fill="#EF4444"/>
    <text x="20" y="30" class="mono" font-size="11.5" font-weight="600" fill="#A19494">FOLLOWERS</text>
    <text x="20" y="76" class="sans" font-size="36" font-weight="800" fill="#FAFAFA">{metrics["followers"]}</text>
  </g>

  <!-- Metric 4: Top Language -->
  <g transform="translate(906, 24)">
    <rect x="0" y="0" width="270" height="102" rx="8" fill="#0B0B0E" stroke="#7F1D1D"/>
    <rect x="0" y="0" width="4" height="102" rx="2" fill="#FF2438"/>
    <text x="20" y="30" class="mono" font-size="11.5" font-weight="600" fill="#A19494">TOP LANGUAGE</text>
    <text x="20" y="74" class="sans" font-size="28" font-weight="800" fill="#FF2438">{metrics["top_lang"]}</text>
  </g>

  <!-- Footer Sync Metadata -->
  <text x="24" y="158" class="mono" font-size="11" fill="#A19494">
    @{escape(USERNAME)} · Updated {metrics["synced_at"]}
  </text>
  <text x="1176" y="158" text-anchor="end" class="mono" font-size="11" fill="#71717A">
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
