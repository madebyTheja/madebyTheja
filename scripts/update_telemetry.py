#!/usr/bin/env python3
"""Update the live GitHub Snapshot badges inside README.md."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "madebyTheja")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
README_PATH = Path(__file__).resolve().parent.parent / "README.md"

START_MARKER = "<!-- TELEMETRY:START -->"
END_MARKER = "<!-- TELEMETRY:END -->"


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
    total_stars = sum(
        int(r.get("stargazers_count") or 0) for r in repos if isinstance(r, dict)
    )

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
        "top_lang": top_lang,
        "synced_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def badge(label: str, value: str, color: str) -> str:
    l_enc = urllib.parse.quote(label, safe="")
    v_enc = urllib.parse.quote(value, safe="")
    return f'<img src="https://img.shields.io/badge/{l_enc}-{v_enc}-{color}?style=for-the-badge&labelColor=090B12" alt="{label}: {value}" />'


def build_block(m: dict[str, str]) -> str:
    return "\n".join(
        [
            START_MARKER,
            '<p align="center">',
            f'  {badge("Public Repos", m["repos"], "FF003C")}',
            f'  {badge("Stars", m["stars"], "00F0FF")}',
            f'  {badge("Followers", m["followers"], "FCEE09")}',
            f'  {badge("Top Language", m["top_lang"], "FF003C")}',
            "</p>",
            f'<p align="center"><sub>Auto-synced via GitHub Actions · Last updated {m["synced_at"]}</sub></p>',
            END_MARKER,
        ]
    )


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

    content = README_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER), re.DOTALL
    )
    new_block = build_block(metrics)
    if pattern.search(content):
        updated = pattern.sub(new_block, content)
    else:
        updated = content.rstrip() + "\n\n" + new_block + "\n"
    README_PATH.write_text(updated, encoding="utf-8")
    print(f"Updated {README_PATH} telemetry for @{USERNAME}: {metrics}")


if __name__ == "__main__":
    main()
