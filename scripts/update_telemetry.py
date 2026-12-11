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
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 230" width="1200" height="230" role="img" aria-label="Live GitHub Royal Telemetry">
  <defs>
    <linearGradient id="hudBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#080C17"/>
      <stop offset="100%" stop-color="#0E1426"/>
    </linearGradient>
    <linearGradient id="radarSweep" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#22D3EE" stop-opacity="0"/>
      <stop offset="100%" stop-color="#22D3EE" stop-opacity="0.32"/>
    </linearGradient>
  </defs>
  <style>
    .serif {{ font-family: 'Cinzel', 'Playfair Display', 'Georgia', serif; font-weight: 700; }}
    .mono {{ font-family: 'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
    @keyframes sweep {{
      from {{ transform: rotate(0deg); }}
      to {{ transform: rotate(360deg); }}
    }}
    @keyframes pulse {{
      0%, 100% {{ opacity: 0.38; }}
      50% {{ opacity: 1; }}
    }}
    .radar {{ transform-origin: 108px 115px; animation: sweep 5.5s linear infinite; }}
    .blip {{ animation: pulse 2.2s ease-in-out infinite; }}
  </style>

  <rect width="1200" height="230" fill="#05070D"/>
  <rect x="12" y="8" width="1176" height="214" rx="3" fill="url(#hudBg)" stroke="#D4AF37" stroke-opacity="0.48" stroke-width="1.3"/>
  <rect x="18" y="14" width="1164" height="202" rx="2" fill="none" stroke="#D4AF37" stroke-opacity="0.18" stroke-width="0.8"/>

  <!-- Left Chronometer / 20% Cyber Radar -->
  <g>
    <circle cx="108" cy="115" r="70" fill="#060912" stroke="#D4AF37" stroke-opacity="0.55" stroke-width="1.3"/>
    <circle cx="108" cy="115" r="46" fill="none" stroke="#D4AF37" stroke-opacity="0.22" stroke-dasharray="3 4"/>
    <circle cx="108" cy="115" r="22" fill="none" stroke="#22D3EE" stroke-opacity="0.28"/>
    <line x1="38" y1="115" x2="178" y2="115" stroke="#D4AF37" stroke-opacity="0.18" stroke-width="1"/>
    <line x1="108" y1="45" x2="108" y2="185" stroke="#D4AF37" stroke-opacity="0.18" stroke-width="1"/>
    <g class="radar">
      <path d="M 108 115 L 108 45 A 70 70 0 0 1 168 80 Z" fill="url(#radarSweep)"/>
      <line x1="108" y1="115" x2="108" y2="45" stroke="#22D3EE" stroke-width="1.5"/>
    </g>
    <circle cx="136" cy="88" r="2.8" fill="#D4AF37" class="blip"/>
    <circle cx="82" cy="138" r="2.5" fill="#22D3EE" class="blip"/>
    <circle cx="108" cy="115" r="3.2" fill="#F3D578"/>
    <text x="108" y="204" text-anchor="middle" class="mono" font-size="9.5" fill="#D4AF37" letter-spacing="1.6">CHRONO // LIVE</text>
  </g>

  <!-- Header Telemetry Title -->
  <text x="214" y="38" class="mono" font-size="11.5" font-weight="700" fill="#D4AF37" letter-spacing="2">
    SOVEREIGN_TELEMETRY <tspan fill="#22D3EE">//</tspan> @{escape(USERNAME)}
  </text>
  <text x="1164" y="38" text-anchor="end" class="mono" font-size="10.5" fill="#67E8F9" letter-spacing="1.4">
    STATE: {metrics["grid_state"]}
  </text>
  <line x1="214" y1="48" x2="1164" y2="48" stroke="#D4AF37" stroke-opacity="0.24" stroke-width="1"/>

  <!-- KPI 1: PUBLIC REPOS -->
  <g transform="translate(214, 64)">
    <rect x="0" y="0" width="224" height="106" rx="2" fill="#0B101D" stroke="#D4AF37" stroke-opacity="0.48" stroke-width="1.1"/>
    <text x="16" y="26" class="mono" font-size="10" font-weight="700" fill="#D4AF37" letter-spacing="1.5">PUBLIC_REPOS</text>
    <text x="16" y="72" class="serif" font-size="36" fill="#F8F4EA">{metrics["repos"]}</text>
    <text x="16" y="94" class="mono" font-size="9.5" fill="#8C8374">DEPLOYED_ARCHIVES</text>
  </g>

  <!-- KPI 2: STARS EARNED -->
  <g transform="translate(454, 64)">
    <rect x="0" y="0" width="224" height="106" rx="2" fill="#120912" stroke="#9E2A3B" stroke-opacity="0.7" stroke-width="1.1"/>
    <text x="16" y="26" class="mono" font-size="10" font-weight="700" fill="#E5989B" letter-spacing="1.5">STARS_EARNED</text>
    <text x="16" y="72" class="serif" font-size="36" fill="#F8F4EA">{metrics["stars"]}</text>
    <text x="16" y="94" class="mono" font-size="9.5" fill="#8C8374">CROWN_ENDORSEMENTS</text>
  </g>

  <!-- KPI 3: FOLLOWERS -->
  <g transform="translate(694, 64)">
    <rect x="0" y="0" width="224" height="106" rx="2" fill="#0B101D" stroke="#D4AF37" stroke-opacity="0.48" stroke-width="1.1"/>
    <text x="16" y="26" class="mono" font-size="10" font-weight="700" fill="#F3D578" letter-spacing="1.5">ALLIED_NODES</text>
    <text x="16" y="72" class="serif" font-size="36" fill="#F8F4EA">{metrics["followers"]}</text>
    <text x="16" y="94" class="mono" font-size="9.5" fill="#8C8374">FOLLOWERS</text>
  </g>

  <!-- KPI 4: PRIMARY CORE (20% Cyber Cyan) -->
  <g transform="translate(934, 64)">
    <rect x="0" y="0" width="230" height="106" rx="2" fill="#08101C" stroke="#22D3EE" stroke-opacity="0.52" stroke-width="1.1"/>
    <text x="16" y="26" class="mono" font-size="10" font-weight="700" fill="#67E8F9" letter-spacing="1.5">PRIMARY_CORE</text>
    <text x="16" y="68" class="serif" font-size="23" fill="#F8F4EA" letter-spacing="1">{metrics["top_lang"]}</text>
    <text x="16" y="94" class="mono" font-size="9.5" fill="#8C8374">DOMINANT_RUNTIME</text>
  </g>

  <!-- Bottom Sync Strip -->
  <text x="214" y="198" class="mono" font-size="10.5" fill="#8C8374" letter-spacing="1.2">
    LAST_SYNC: <tspan fill="#F3D578">{metrics["synced_at"]}</tspan>  <tspan fill="#22D3EE">//</tspan>  AUTO-SYNCED VIA GITHUB ACTIONS
  </text>

  <!-- Subtle Gold + Cyan Signal Equalizer -->
  <g transform="translate(1072, 182)">
    <rect x="0" y="6" width="4" height="12" fill="#D4AF37">
      <animate attributeName="height" values="6;15;6" dur="1.3s" repeatCount="indefinite"/>
      <animate attributeName="y" values="12;3;12" dur="1.3s" repeatCount="indefinite"/>
    </rect>
    <rect x="10" y="3" width="4" height="15" fill="#F3D578">
      <animate attributeName="height" values="15;5;15" dur="1.0s" repeatCount="indefinite"/>
      <animate attributeName="y" values="3;13;3" dur="1.0s" repeatCount="indefinite"/>
    </rect>
    <rect x="20" y="5" width="4" height="13" fill="#D4AF37">
      <animate attributeName="height" values="8;16;8" dur="1.5s" repeatCount="indefinite"/>
      <animate attributeName="y" values="10;2;10" dur="1.5s" repeatCount="indefinite"/>
    </rect>
    <rect x="30" y="7" width="4" height="11" fill="#22D3EE">
      <animate attributeName="height" values="14;4;14" dur="1.1s" repeatCount="indefinite"/>
      <animate attributeName="y" values="4;14;4" dur="1.1s" repeatCount="indefinite"/>
    </rect>
    <rect x="40" y="4" width="4" height="14" fill="#D4AF37">
      <animate attributeName="height" values="5;16;5" dur="1.4s" repeatCount="indefinite"/>
      <animate attributeName="y" values="13;2;13" dur="1.4s" repeatCount="indefinite"/>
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
