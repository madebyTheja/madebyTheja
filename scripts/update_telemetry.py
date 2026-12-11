#!/usr/bin/env python3
"""Generate assets/telemetry-hud.svg from live GitHub REST API metrics."""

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
OUTPUT_PATH = Path(__file__).resolve().parent.parent / "assets" / "telemetry-hud.svg"


def fetch_json(url: str) -> object:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-telemetry-hud",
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
    top_lang = langs.most_common(1)[0][0].upper() if langs else "POLYGLOT"
    grid_state = "ACTIVE_GRID" if public_repos > 0 else "STANDBY_READY"

    return {
        "repos": f"{public_repos:02d}",
        "stars": f"{total_stars:02d}",
        "followers": f"{followers:02d}",
        "top_lang": escape(top_lang[:14]),
        "grid_state": grid_state,
        "synced_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def render_svg(metrics: dict[str, str]) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 230" width="1200" height="230" role="img" aria-label="Live GitHub Telemetry HUD">
  <defs>
    <linearGradient id="hudBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#070910"/>
      <stop offset="100%" stop-color="#0D1220"/>
    </linearGradient>
    <linearGradient id="radarSweep" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#00F0FF" stop-opacity="0"/>
      <stop offset="100%" stop-color="#00F0FF" stop-opacity="0.45"/>
    </linearGradient>
  </defs>
  <style>
    .mono {{ font-family: 'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
    .head {{ font-family: 'Orbitron', 'Rajdhani', 'Segoe UI', system-ui, sans-serif; font-weight: 800; }}
    @keyframes sweep {{
      from {{ transform: rotate(0deg); }}
      to {{ transform: rotate(360deg); }}
    }}
    @keyframes pulse {{
      0%, 100% {{ opacity: 0.35; }}
      50% {{ opacity: 1; }}
    }}
    .radar {{ transform-origin: 108px 115px; animation: sweep 4.5s linear infinite; }}
    .blip {{ animation: pulse 1.8s ease-in-out infinite; }}
  </style>

  <rect width="1200" height="230" fill="#05060A"/>
  <polygon points="16,8 1184,8 1192,16 1192,214 1184,222 16,222 8,214 8,16"
           fill="url(#hudBg)" stroke="#1E293B" stroke-width="1.5"/>

  <!-- Left Radar Scanner -->
  <g>
    <circle cx="108" cy="115" r="72" fill="#050811" stroke="#00F0FF" stroke-opacity="0.45" stroke-width="1.4"/>
    <circle cx="108" cy="115" r="48" fill="none" stroke="#00F0FF" stroke-opacity="0.22" stroke-dasharray="4 4"/>
    <circle cx="108" cy="115" r="24" fill="none" stroke="#00F0FF" stroke-opacity="0.22"/>
    <line x1="36" y1="115" x2="180" y2="115" stroke="#1E293B" stroke-width="1"/>
    <line x1="108" y1="43" x2="108" y2="187" stroke="#1E293B" stroke-width="1"/>
    <g class="radar">
      <path d="M 108 115 L 108 43 A 72 72 0 0 1 170 79 Z" fill="url(#radarSweep)"/>
      <line x1="108" y1="115" x2="108" y2="43" stroke="#00F0FF" stroke-width="1.8"/>
    </g>
    <circle cx="136" cy="88" r="3" fill="#FF003C" class="blip"/>
    <circle cx="82" cy="138" r="2.5" fill="#FCEE09" class="blip"/>
    <circle cx="108" cy="115" r="3.5" fill="#00FF9F"/>
    <text x="108" y="206" text-anchor="middle" class="mono" font-size="10" fill="#00F0FF" letter-spacing="1.5">SCAN // LIVE</text>
  </g>

  <!-- Header Telemetry Title -->
  <text x="214" y="38" class="mono" font-size="11.5" font-weight="700" fill="#FCEE09" letter-spacing="2">
    // LIVE_GITHUB_TELEMETRY :: @{escape(USERNAME)}
  </text>
  <text x="1166" y="38" text-anchor="end" class="mono" font-size="11" fill="#00FF9F" letter-spacing="1.4">
    STATE: {metrics["grid_state"]}
  </text>
  <line x1="214" y1="48" x2="1166" y2="48" stroke="#1E293B" stroke-width="1"/>

  <!-- KPI 1: PUBLIC REPOS -->
  <g transform="translate(214, 64)">
    <polygon points="10,0 224,0 224,96 212,108 0,108 0,10" fill="#0B1120" stroke="#00F0FF" stroke-opacity="0.65" stroke-width="1.3"/>
    <text x="16" y="26" class="mono" font-size="10.5" font-weight="700" fill="#00F0FF" letter-spacing="1.5">PUBLIC_REPOS</text>
    <text x="16" y="74" class="head" font-size="36" fill="#F8FAFC">{metrics["repos"]}</text>
    <text x="16" y="96" class="mono" font-size="10" fill="#64748B">DEPLOYED_NODES</text>
  </g>

  <!-- KPI 2: STARS EARNED -->
  <g transform="translate(454, 64)">
    <polygon points="10,0 224,0 224,96 212,108 0,108 0,10" fill="#140911" stroke="#FF003C" stroke-opacity="0.65" stroke-width="1.3"/>
    <text x="16" y="26" class="mono" font-size="10.5" font-weight="700" fill="#FF003C" letter-spacing="1.5">STARS_EARNED</text>
    <text x="16" y="74" class="head" font-size="36" fill="#F8FAFC">{metrics["stars"]}</text>
    <text x="16" y="96" class="mono" font-size="10" fill="#64748B">SIGNAL_AMPLITUDE</text>
  </g>

  <!-- KPI 3: FOLLOWERS -->
  <g transform="translate(694, 64)">
    <polygon points="10,0 224,0 224,96 212,108 0,108 0,10" fill="#121107" stroke="#FCEE09" stroke-opacity="0.65" stroke-width="1.3"/>
    <text x="16" y="26" class="mono" font-size="10.5" font-weight="700" fill="#FCEE09" letter-spacing="1.5">NETRUNNERS_LINKED</text>
    <text x="16" y="74" class="head" font-size="36" fill="#F8FAFC">{metrics["followers"]}</text>
    <text x="16" y="96" class="mono" font-size="10" fill="#64748B">FOLLOWERS</text>
  </g>

  <!-- KPI 4: PRIMARY CORE -->
  <g transform="translate(934, 64)">
    <polygon points="10,0 232,0 232,96 220,108 0,108 0,10" fill="#100A1B" stroke="#9D4EDD" stroke-opacity="0.7" stroke-width="1.3"/>
    <text x="16" y="26" class="mono" font-size="10.5" font-weight="700" fill="#C77DFF" letter-spacing="1.5">PRIMARY_CORE</text>
    <text x="16" y="70" class="head" font-size="24" fill="#F8FAFC">{metrics["top_lang"]}</text>
    <text x="16" y="96" class="mono" font-size="10" fill="#64748B">DOMINANT_RUNTIME</text>
  </g>

  <!-- Bottom Sync Strip -->
  <text x="214" y="200" class="mono" font-size="11" fill="#94A3B8" letter-spacing="1.2">
    LAST_SYNC: <tspan fill="#00F0FF">{metrics["synced_at"]}</tspan>  //  AUTO-UPDATED VIA GITHUB ACTIONS
  </text>

  <!-- Equalizer Bars -->
  <g transform="translate(1070, 184)">
    <rect x="0" y="6" width="5" height="12" fill="#00F0FF">
      <animate attributeName="height" values="6;16;6" dur="1.1s" repeatCount="indefinite"/>
      <animate attributeName="y" values="12;2;12" dur="1.1s" repeatCount="indefinite"/>
    </rect>
    <rect x="10" y="2" width="5" height="16" fill="#FF003C">
      <animate attributeName="height" values="16;5;16" dur="0.9s" repeatCount="indefinite"/>
      <animate attributeName="y" values="2;13;2" dur="0.9s" repeatCount="indefinite"/>
    </rect>
    <rect x="20" y="4" width="5" height="14" fill="#FCEE09">
      <animate attributeName="height" values="8;18;8" dur="1.3s" repeatCount="indefinite"/>
      <animate attributeName="y" values="10;0;10" dur="1.3s" repeatCount="indefinite"/>
    </rect>
    <rect x="30" y="8" width="5" height="10" fill="#00FF9F">
      <animate attributeName="height" values="14;4;14" dur="1.0s" repeatCount="indefinite"/>
      <animate attributeName="y" values="4;14;4" dur="1.0s" repeatCount="indefinite"/>
    </rect>
    <rect x="40" y="3" width="5" height="15" fill="#00F0FF">
      <animate attributeName="height" values="5;17;5" dur="1.2s" repeatCount="indefinite"/>
      <animate attributeName="y" values="13;1;13" dur="1.2s" repeatCount="indefinite"/>
    </rect>
  </g>
</svg>
"""


def main() -> None:
    try:
        metrics = collect_metrics(USERNAME)
    except (urllib.error.URLError, TimeoutError, ValueError):
        metrics = {
            "repos": "00",
            "stars": "00",
            "followers": "00",
            "top_lang": "POLYGLOT",
            "grid_state": "STANDBY_READY",
            "synced_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        }
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(render_svg(metrics), encoding="utf-8")
    print(f"Updated {OUTPUT_PATH} for @{USERNAME}: {metrics}")


if __name__ == "__main__":
    main()
