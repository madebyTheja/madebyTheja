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
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 180" width="1200" height="180" role="img" aria-label="GitHub Stats - Marvel Comics Panels">
  <style>
    .comic {{ font-family: 'Impact', 'Arial Black', 'Segoe UI', system-ui, sans-serif; }}
    .sans {{ font-family: 'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif; }}
    .mono {{ font-family: 'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
  </style>

  <rect x="4" y="4" width="1192" height="172" rx="8" fill="#000000"/>
  <rect x="0" y="0" width="1192" height="172" rx="8" fill="#10141F" stroke="#2D3548" stroke-width="2.2"/>

  <!-- Public Repos -->
  <g transform="translate(22, 20)">
    <rect x="0" y="0" width="268" height="100" rx="6" fill="#181D2B" stroke="#E62429" stroke-width="1.8"/>
    <rect x="0" y="0" width="268" height="24" rx="4" fill="#E62429"/>
    <text x="14" y="16" class="mono" font-size="11.5" font-weight="800" fill="#FFFFFF">PUBLIC REPOS</text>
    <text x="16" y="76" class="comic" font-size="38" fill="#FFFFFF" letter-spacing="1">{metrics["repos"]}</text>
  </g>

  <!-- Stars -->
  <g transform="translate(314, 20)">
    <rect x="0" y="0" width="268" height="100" rx="6" fill="#181D2B" stroke="#FACC15" stroke-width="1.8"/>
    <rect x="0" y="0" width="268" height="24" rx="4" fill="#FACC15"/>
    <text x="14" y="16" class="mono" font-size="11.5" font-weight="800" fill="#090B12">STARS EARNED</text>
    <text x="16" y="76" class="comic" font-size="38" fill="#FFFFFF" letter-spacing="1">{metrics["stars"]}</text>
  </g>

  <!-- Followers -->
  <g transform="translate(606, 20)">
    <rect x="0" y="0" width="268" height="100" rx="6" fill="#181D2B" stroke="#38BDF8" stroke-width="1.8"/>
    <rect x="0" y="0" width="268" height="24" rx="4" fill="#38BDF8"/>
    <text x="14" y="16" class="mono" font-size="11.5" font-weight="800" fill="#090B12">FOLLOWERS</text>
    <text x="16" y="76" class="comic" font-size="38" fill="#FFFFFF" letter-spacing="1">{metrics["followers"]}</text>
  </g>

  <!-- Top Language -->
  <g transform="translate(898, 20)">
    <rect x="0" y="0" width="272" height="100" rx="6" fill="#181D2B" stroke="#F4F4F5" stroke-width="1.8"/>
    <rect x="0" y="0" width="272" height="24" rx="4" fill="#F4F4F5"/>
    <text x="14" y="16" class="mono" font-size="11.5" font-weight="800" fill="#090B12">TOP LANGUAGE</text>
    <text x="16" y="74" class="comic" font-size="30" fill="#FACC15" letter-spacing="1">{metrics["top_lang"]}</text>
  </g>

  <!-- High-Contrast Footer Sync Metadata -->
  <text x="22" y="150" class="mono" font-size="12" font-weight="600" fill="#E4E4E7">
    @{escape(USERNAME)} · Updated {metrics["synced_at"]}
  </text>
  <text x="1170" y="150" text-anchor="end" class="mono" font-size="12" font-weight="600" fill="#94A3B8">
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
