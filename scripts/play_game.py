#!/usr/bin/env python3
"""Spider-Grid: playable Black & Red Tic-Tac-Toe game for the GitHub profile README.

Usage:
  python scripts/play_game.py --render
  python scripts/play_game.py --title "PLAY: MOVE 5" --player "octocat"

Only uses Python stdlib and theme.py so it runs cleanly in GitHub Actions with
zero third-party dependencies.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

from theme import MONO, ROOT, SANS, esc, font_css, load_profile, wrap, write_svg

STATE_PATH = ROOT / "game_state.json"
BOARD_SVG = ROOT / "assets" / "generated" / "game-board.svg"
README_PATH = ROOT / "README.md"
REPLY_PATH = ROOT / "game_reply.md"

START_MARKER = "<!-- GAME:START -->"
END_MARKER = "<!-- GAME:END -->"

WIN_LINES = [
    (0, 1, 2),
    (3, 4, 5),
    (6, 7, 8),
    (0, 3, 6),
    (1, 4, 7),
    (2, 5, 8),
    (0, 4, 8),
    (2, 4, 6),
]

MOVE_RE = re.compile(r"^\s*PLAY\s*:\s*MOVE\s+([1-9])\s*$", re.IGNORECASE)
RESET_RE = re.compile(r"^\s*PLAY\s*:\s*RESET\s*$", re.IGNORECASE)
USER_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def safe_player(raw: str) -> str:
    cleaned = (raw or "").strip().lstrip("@")
    return cleaned if USER_RE.match(cleaned) else "visitor"


def default_state() -> dict:
    return {
        "board": [""] * 9,
        "status": "playing",
        "winner_line": None,
        "score": {"visitors": 0, "bot": 0, "draws": 0, "games": 0},
        "last_player": "",
        "last_move": "",
        "last_message": "Your turn — click any open square below to drop an X. Spider-Bot replies with O.",
        "history": [],
        "updated_at": now_utc(),
    }


def load_state() -> dict:
    if not STATE_PATH.exists():
        return default_state()
    data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if not isinstance(data.get("board"), list) or len(data["board"]) != 9:
        return default_state()
    return data


def save_state(state: dict) -> None:
    STATE_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def check_winner(board: list[str]) -> tuple[str | None, list[int] | None]:
    for a, b, c in WIN_LINES:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a], [a, b, c]
    if all(cell for cell in board):
        return "DRAW", None
    return None, None


def minimax(board: list[str], maximizing: bool) -> int:
    winner, _ = check_winner(board)
    if winner == "O":
        return 10
    if winner == "X":
        return -10
    if winner == "DRAW":
        return 0

    best = -999 if maximizing else 999
    for idx in range(9):
        if board[idx]:
            continue
        board[idx] = "O" if maximizing else "X"
        score = minimax(board, not maximizing)
        board[idx] = ""
        best = max(best, score) if maximizing else min(best, score)
    return best


def pick_bot_move(board: list[str], rng: random.Random | None = None) -> int | None:
    empty = [i for i, cell in enumerate(board) if not cell]
    if not empty:
        return None

    rng = rng or random.Random()

    # Always take an immediate winning move for O.
    for idx in empty:
        board[idx] = "O"
        winner, _ = check_winner(board)
        board[idx] = ""
        if winner == "O":
            return idx

    # Always block an immediate winning move for X.
    for idx in empty:
        board[idx] = "X"
        winner, _ = check_winner(board)
        board[idx] = ""
        if winner == "X":
            return idx

    # Otherwise play optimal minimax 75% of the time so skilled visitors can beat the bot.
    if rng.random() < 0.25:
        return rng.choice(empty)

    best_score = -999
    best_moves: list[int] = []
    for idx in empty:
        board[idx] = "O"
        score = minimax(board, False)
        board[idx] = ""
        if score > best_score:
            best_score = score
            best_moves = [idx]
        elif score == best_score:
            best_moves.append(idx)
    return rng.choice(best_moves)


def apply_command(state: dict, title: str, raw_player: str, rng: random.Random | None = None) -> tuple[bool, str]:
    player = safe_player(raw_player)
    ts = now_utc()

    if RESET_RE.match(title or ""):
        state["board"] = [""] * 9
        state["status"] = "playing"
        state["winner_line"] = None
        state["last_player"] = player
        state["last_move"] = f"@{player} started a new match"
        state["last_message"] = f"Fresh grid ready (reset by @{player}). Click any square 1–9 to play X!"
        state["history"] = ([{"ts": ts, "player": player, "action": "RESET", "result": "New match started"}] + state.get("history", []))[:8]
        state["updated_at"] = ts
        return True, f"🕷️ **Spider-Grid reset** by @{player}! A fresh board is live on the profile README — pick any square 1–9 to make the first move."

    m = MOVE_RE.match(title or "")
    if not m:
        return False, (
            "⚠️ Unrecognized game command. Use the clickable buttons on the profile README, "
            "or open an issue titled `PLAY: MOVE 5` (1–9) or `PLAY: RESET`."
        )

    cell_num = int(m.group(1))
    idx = cell_num - 1

    if state["status"] != "playing":
        return False, (
            f"🕷️ The current match has already ended (`{state['status']}`). "
            "Click **Reset / New Game** on the README (or open an issue titled `PLAY: RESET`) to start a new round!"
        )

    if state["board"][idx]:
        return False, (
            f"⚠️ Square **#{cell_num}** is already taken by `{state['board'][idx]}`. "
            "Pick one of the open crimson **PLAY** buttons on the profile README."
        )

    state["board"][idx] = "X"
    state["last_player"] = player
    state["updated_at"] = ts

    winner, win_line = check_winner(state["board"])
    if winner == "X":
        state["status"] = "x_win"
        state["winner_line"] = win_line
        state["score"]["visitors"] += 1
        state["score"]["games"] += 1
        state["last_move"] = f"@{player} → #{cell_num} (WIN)"
        state["last_message"] = f"@{player} outsmarted Spider-Bot on square #{cell_num}! Click New Game to rematch."
        state["history"] = ([{"ts": ts, "player": player, "action": f"X → #{cell_num}", "result": "Visitor victory"}] + state.get("history", []))[:8]
        return True, (
            f"🎉 **VICTORY!** @{player} dropped **X** on square **#{cell_num}** and defeated Spider-Bot! "
            f"Scoreboard updated (`Visitors {state['score']['visitors']} — {state['score']['bot']} Bot`). "
            "The profile README updates in ~15s."
        )

    if winner == "DRAW":
        state["status"] = "draw"
        state["winner_line"] = None
        state["score"]["draws"] += 1
        state["score"]["games"] += 1
        state["last_move"] = f"@{player} → #{cell_num} (DRAW)"
        state["last_message"] = f"Stalemate! @{player} locked down square #{cell_num}. Click New Game for another round."
        state["history"] = ([{"ts": ts, "player": player, "action": f"X → #{cell_num}", "result": "Draw"}] + state.get("history", []))[:8]
        return True, (
            f"🤝 **DRAW!** @{player} placed **X** on square **#{cell_num}** and sealed a stalemate against Spider-Bot. "
            "Click **Reset / New Game** on the README to play again!"
        )

    # Bot counter-move
    bot_idx = pick_bot_move(state["board"], rng=rng)
    bot_num = (bot_idx + 1) if bot_idx is not None else 0
    if bot_idx is not None:
        state["board"][bot_idx] = "O"

    winner, win_line = check_winner(state["board"])
    if winner == "O":
        state["status"] = "o_win"
        state["winner_line"] = win_line
        state["score"]["bot"] += 1
        state["score"]["games"] += 1
        state["last_move"] = f"@{player} → #{cell_num} · BOT → #{bot_num} (BOT WIN)"
        state["last_message"] = f"Spider-Bot countered on #{bot_num} and won the grid! Click New Game for a rematch."
        state["history"] = ([{"ts": ts, "player": player, "action": f"X → #{cell_num} / O → #{bot_num}", "result": "Bot won"}] + state.get("history", []))[:8]
        return True, (
            f"🕸️ **Spider-Bot wins!** You played **X** on **#{cell_num}**, and Spider-Bot countered with **O** on **#{bot_num}** "
            f"for three in a row. Scoreboard: `Visitors {state['score']['visitors']} — {state['score']['bot']} Bot`."
        )

    if winner == "DRAW":
        state["status"] = "draw"
        state["winner_line"] = None
        state["score"]["draws"] += 1
        state["score"]["games"] += 1
        state["last_move"] = f"@{player} → #{cell_num} · BOT → #{bot_num} (DRAW)"
        state["last_message"] = f"Draw after Spider-Bot filled #{bot_num}! Click New Game to break the tie."
        state["history"] = ([{"ts": ts, "player": player, "action": f"X → #{cell_num} / O → #{bot_num}", "result": "Draw"}] + state.get("history", []))[:8]
        return True, (
            f"🤝 **DRAW!** You played **X** on **#{cell_num}**, and Spider-Bot answered on **#{bot_num}** to finish in a draw."
        )

    state["last_move"] = f"@{player} → #{cell_num} · BOT → #{bot_num}"
    state["last_message"] = f"@{player} played #{cell_num}; Spider-Bot countered on #{bot_num}. Your turn — pick an open square!"
    state["history"] = ([{"ts": ts, "player": player, "action": f"X → #{cell_num} / O → #{bot_num}", "result": "In progress"}] + state.get("history", []))[:8]
    return True, (
        f"🕷️ **Move registered!** @{player} dropped **X** on **#{cell_num}**, and Spider-Bot countered with **O** on **#{bot_num}**.\n\n"
        "Refresh the profile README in ~15 seconds to see the updated board and make the next move!"
    )


def render_board_svg(state: dict, t: dict) -> str:
    W, H = 1200, 420
    x0, y0, cell, gap = 48, 36, 96, 12
    board = state["board"]
    win_line = state.get("winner_line")
    win_set = set(win_line) if isinstance(win_line, list) else set()

    cells_svg = []
    for i, mark in enumerate(board):
        r, c = divmod(i, 3)
        cx = x0 + c * (cell + gap)
        cy = y0 + r * (cell + gap)
        midx = cx + cell / 2
        midy = cy + cell / 2
        is_win = i in win_set

        if mark == "X":
            bg = "#1A070A" if is_win else "#14080A"
            border = t["ember"] if is_win else "#7F1D1D"
            inner = (
                f'<text x="{cx + 9}" y="{cy + 17}" font-family="{MONO}" font-weight="500" font-size="10" fill="{t["muted"]}">{i + 1}</text>'
                f'<g transform="translate({midx:.1f},{midy:.1f})" stroke-linecap="square">'
                f'<path d="M-23,-23 L23,23 M23,-23 L-23,23" stroke="{t["ember"]}" stroke-width="11" stroke-opacity="0.32"/>'
                f'<path d="M-21,-21 L21,21 M21,-21 L-21,21" stroke="{t["ember"]}" stroke-width="6.5"/>'
                f'<path d="M-21,-21 L21,21 M21,-21 L-21,21" stroke="{t["field"]}" stroke-width="2" stroke-opacity="0.85"/>'
                f"</g>"
            )
        elif mark == "O":
            bg = "#16161C" if is_win else "#0A0B10"
            border = t["nova"] if is_win else "#3F3F46"
            inner = (
                f'<text x="{cx + 9}" y="{cy + 17}" font-family="{MONO}" font-weight="500" font-size="10" fill="{t["muted"]}">{i + 1}</text>'
                f'<g transform="translate({midx:.1f},{midy:.1f})">'
                f'<circle r="24" fill="none" stroke="{t["nova"]}" stroke-width="7"/>'
                f'<circle r="24" fill="none" stroke="{t["ember"]}" stroke-width="1.5" stroke-dasharray="12 138" stroke-opacity="0.9"/>'
                f"</g>"
            )
        else:
            bg = t["space"]
            border = t["line"]
            inner = (
                f'<path d="M{cx + 12},{cy + 16} V{cy + 12} H{cx + 16} M{cx + cell - 16},{cy + cell - 12} H{cx + cell - 12} V{cy + cell - 16}" '
                f'fill="none" stroke="{t["ember"]}" stroke-opacity="0.30" stroke-width="1.2"/>'
                f'<text x="{midx:.1f}" y="{midy + 10:.1f}" text-anchor="middle" font-family="{MONO}" font-weight="700" font-size="28" fill="#4A4A5A">{i + 1}</text>'
            )

        cells_svg.append(
            f'<rect x="{cx}" y="{cy}" width="{cell}" height="{cell}" rx="12" fill="{bg}" stroke="{border}" stroke-width="1.6"/>'
            + inner
        )

    strike_svg = ""
    if isinstance(win_line, list) and len(win_line) == 3:
        r0, c0 = divmod(win_line[0], 3)
        r2, c2 = divmod(win_line[2], 3)
        lx1 = x0 + c0 * (cell + gap) + cell / 2
        ly1 = y0 + r0 * (cell + gap) + cell / 2
        lx2 = x0 + c2 * (cell + gap) + cell / 2
        ly2 = y0 + r2 * (cell + gap) + cell / 2
        strike_svg = (
            f'<line x1="{lx1:.1f}" y1="{ly1:.1f}" x2="{lx2:.1f}" y2="{ly2:.1f}" stroke="{t["ember"]}" stroke-width="12" stroke-linecap="round" stroke-opacity="0.45"/>'
            f'<line x1="{lx1:.1f}" y1="{ly1:.1f}" x2="{lx2:.1f}" y2="{ly2:.1f}" stroke="{t["nova"]}" stroke-width="3.5" stroke-linecap="round"/>'
        )

    status = state.get("status", "playing")
    if status == "playing":
        badge_txt, badge_fill, badge_text = "YOUR TURN", t["ember"], t["nova"]
    elif status == "x_win":
        badge_txt, badge_fill, badge_text = "YOU WIN", t["ember"], t["nova"]
    elif status == "o_win":
        badge_txt, badge_fill, badge_text = "BOT WINS", "none", t["nova"]
    else:
        badge_txt, badge_fill, badge_text = "DRAW", "none", t["muted"]

    msg_lines = wrap(state.get("last_message", ""), 58)[:2]
    msg_svg = "".join(
        f'<text x="418" y="{166 + i * 26}" font-family="{SANS}" font-weight="500" font-size="19" fill="#E4E4E7">{esc(line)}</text>'
        for i, line in enumerate(msg_lines)
    )

    sc = state.get("score", {"visitors": 0, "bot": 0, "draws": 0, "games": 0})
    cards = [
        ("VISITORS (X)", sc.get("visitors", 0), t["ember"]),
        ("SPIDER-BOT (O)", sc.get("bot", 0), t["nova"]),
        ("DRAWS", sc.get("draws", 0), "#52525B"),
    ]
    score_svg = []
    for i, (label, val, accent) in enumerate(cards):
        sx = 418 + i * 244
        score_svg.append(
            f'<rect x="{sx}" y="218" width="228" height="82" rx="12" fill="{t["space"]}" stroke="{t["line"]}" stroke-width="1.3"/>'
            f'<rect x="{sx}" y="232" width="4" height="54" rx="2" fill="{accent}"/>'
            f'<text x="{sx + 20}" y="247" font-family="{MONO}" font-weight="700" font-size="11.5" letter-spacing="1.4" fill="{t["muted"]}">{label}</text>'
            f'<text x="{sx + 20}" y="286" font-family="{SANS}" font-weight="700" font-size="36" letter-spacing="-1" fill="{t["nova"]}">{int(val)}</text>'
        )

    last_move = state.get("last_move") or "waiting for opening move — pick square 1–9"
    last_move_short = last_move[:62]

    corner_web = (
        f'<path d="M{W},0 L{W - 140},0 M{W},0 L{W},140 M{W},0 L{W - 102},102 '
        f'M{W - 72},0 A72,72 0 0,0 {W},72 M{W - 120},0 A120,120 0 0,0 {W},120" '
        f'fill="none" stroke="{t["ember"]}" stroke-opacity="0.22" stroke-width="1.2"/>'
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Spider-Grid Tic-Tac-Toe vs Spider-Bot. {esc(state.get('last_message', ''))}">
  <defs>
    <style>
{font_css("sg500", "sg700", "mono500", "mono700")}
      .caret{{animation:blink 1s steps(1) infinite}}
      @keyframes blink{{50%{{opacity:0}}}}
      @media (prefers-reduced-motion: reduce){{.caret{{animation:none}}}}
    </style>
    <clipPath id="c"><rect width="{W}" height="{H}" rx="18"/></clipPath>
    <pattern id="tone" width="7" height="7" patternUnits="userSpaceOnUse"><circle cx="3.5" cy="3.5" r="1.2" fill="{t["ember"]}"/></pattern>
    <linearGradient id="tf" x1="1" x2="0.55"><stop offset="0" stop-color="#fff" stop-opacity="0.22"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
    <mask id="tm"><rect width="{W}" height="{H}" fill="url(#tf)"/></mask>
  </defs>
  <g clip-path="url(#c)">
    <rect width="{W}" height="{H}" fill="{t["panel"]}"/>
    <rect width="{W}" height="{H}" fill="url(#tone)" mask="url(#tm)"/>
    {corner_web}
    <rect width="5" height="64" y="36" fill="{t["ember"]}"/>

    <!-- 3x3 Board -->
    <rect x="{x0 - 12}" y="{y0 - 12}" width="{cell * 3 + gap * 2 + 24}" height="{cell * 3 + gap * 2 + 24}" rx="18" fill="#09090D" stroke="{t["line"]}" stroke-width="1.2"/>
    {"".join(cells_svg)}
    {strike_svg}

    <!-- Vertical Divider -->
    <line x1="392" y1="36" x2="392" y2="346" stroke="{t["line"]}" stroke-width="1"/>

    <!-- Right Arcade HUD -->
    <text x="418" y="58" font-family="{MONO}" font-weight="700" font-size="14" letter-spacing="1.5" fill="{t["ember"]}">GAME.01</text>
    <text x="498" y="58" font-family="{MONO}" font-weight="500" font-size="14" letter-spacing="1.4" fill="{t["muted"]}">/ INTERACTIVE · VS SPIDER-BOT</text>

    <rect x="1028" y="38" width="124" height="28" rx="14" fill="{badge_fill}" stroke="{t["ember"] if status != 'draw' else t['muted']}" stroke-width="1.5"/>
    <text x="1090" y="57" text-anchor="middle" font-family="{MONO}" font-weight="700" font-size="12" letter-spacing="1.3" fill="{badge_text}">{badge_txt}</text>

    <g transform="translate(418,124)">
      <text x="2.5" y="2.5" font-family="{SANS}" font-weight="700" font-size="54" letter-spacing="-1.6" fill="{t["ember"]}" fill-opacity="0.72">Spider-Grid</text>
      <text x="0" y="0" font-family="{SANS}" font-weight="700" font-size="54" letter-spacing="-1.6" fill="{t["nova"]}">Spider-Grid</text>
    </g>

    {msg_svg}
    {"".join(score_svg)}

    <text x="418" y="338" font-family="{MONO}" font-weight="500" font-size="13.5" fill="{t["muted"]}">
      <tspan fill="{t["ember"]}" font-weight="700">&gt; </tspan>{esc(last_move_short)}
    </text>

    <!-- Bottom Bar -->
    <rect y="{H - 46}" width="{W}" height="46" fill="#040406" fill-opacity="0.94"/>
    <line x1="0" y1="{H - 46}" x2="{W}" y2="{H - 46}" stroke="{t["ember"]}" stroke-opacity="0.5"/>
    <circle cx="52" cy="{H - 23}" r="4.5" fill="{t["ember"]}">
      <animate attributeName="opacity" values="1;0.3;1" dur="2s" repeatCount="indefinite"/>
    </circle>
    <text x="68" y="{H - 18}" font-family="{MONO}" font-weight="500" font-size="12.5" letter-spacing="1.2" fill="{t["muted"]}">CLICK A SQUARE BELOW  ·  OPENS PRE-FILLED ISSUE  ·  BOT PLAYS IN ~15S</text>
    <text x="{W - 48}" y="{H - 18}" text-anchor="end" font-family="{MONO}" font-weight="700" font-size="12.5" letter-spacing="1.2" fill="{t["nova"]}">MATCHES: {int(sc.get("games", 0))}</text>
  </g>
  <rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="17.5" fill="none" stroke="{t["line"]}" stroke-width="1.5"/>
</svg>
'''


def _issue_url(repo: str, title: str, body: str) -> str:
    q = urllib.parse.urlencode({"title": title, "body": body})
    return f"https://github.com/{repo}/issues/new?{q}"


def build_readme_block(state: dict, repo: str) -> str:
    board = state["board"]
    playing = state.get("status") == "playing"

    rows = []
    for r in range(3):
        cols = []
        for c in range(3):
            idx = r * 3 + c
            num = idx + 1
            mark = board[idx]
            if mark == "X":
                cell_html = f'<img src="https://img.shields.io/badge/{num}-X-991B1B?style=for-the-badge&amp;labelColor=060609" alt="Square {num}: X" />'
            elif mark == "O":
                cell_html = f'<img src="https://img.shields.io/badge/{num}-O-FAFAFA?style=for-the-badge&amp;labelColor=060609" alt="Square {num}: O" />'
            elif playing:
                url = _issue_url(
                    repo,
                    f"PLAY: MOVE {num}",
                    f"Hit **Create** to drop an **X** on square **#{num}** and challenge Spider-Bot! 🕷️",
                )
                cell_html = f'<a href="{esc(url)}"><img src="https://img.shields.io/badge/{num}-PLAY-E62429?style=for-the-badge&amp;labelColor=0D0E13" alt="Play square {num}" /></a>'
            else:
                cell_html = f'<img src="https://img.shields.io/badge/{num}-OPEN-2A1216?style=for-the-badge&amp;labelColor=060609" alt="Square {num}: Open" />'
            cols.append(f'      <td align="center" width="128">{cell_html}</td>')
        rows.append("    <tr>\n" + "\n".join(cols) + "\n    </tr>")

    reset_url = _issue_url(
        repo,
        "PLAY: RESET",
        "Hit **Create** to reset the Spider-Grid board and start a fresh match! 🕸️",
    )

    history_rows = []
    for item in state.get("history", [])[:6]:
        p = esc(item.get("player", "visitor"))
        act = esc(item.get("action", ""))
        res = esc(item.get("result", ""))
        ts = esc(item.get("ts", ""))
        history_rows.append(f"| `{ts}` | @{p} | `{act}` | {res} |")
    if history_rows:
        hist_md = "\n".join(
            [
                "| Time (UTC) | Player | Move | Outcome |",
                "| --- | --- | --- | --- |",
                *history_rows,
            ]
        )
    else:
        hist_md = "_No moves yet — be the very first challenger to drop an **X**!_"

    lines = [
        START_MARKER,
        f'<img src="./assets/generated/game-board.svg" width="100%" alt="Spider-Grid: playable Black and Red Tic-Tac-Toe game" />',
        "",
        '<div align="center">',
        "",
        "<table>",
        "\n".join(rows),
        "</table>",
        "",
        f'<a href="{esc(reset_url)}"><img src="https://img.shields.io/badge/Reset-New_Game-2A1216?style=for-the-badge&amp;labelColor=060609" alt="Reset / New Game" /></a>',
        "",
        "</div>",
        "",
        "<details>",
        "<summary><strong>How to play Spider-Grid &amp; recent move log</strong></summary>",
        "<br />",
        "",
        "1. Click any crimson **`PLAY`** button (`1`–`9`) above to open a pre-filled GitHub Issue.",
        "2. Press **Create** — a GitHub Action validates your move, runs **Spider-Bot (`O`)**, updates the SVG board, and closes the issue automatically (~15s).",
        "3. Refresh the profile to see your `@username` on the live board and move log below!",
        "",
        hist_md,
        "",
        "</details>",
        END_MARKER,
    ]
    return "\n".join(lines)


def update_readme(state: dict, repo: str) -> None:
    content = README_PATH.read_text(encoding="utf-8")
    pattern = re.compile(re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER), re.DOTALL)
    block = build_readme_block(state, repo)
    if pattern.search(content):
        updated = pattern.sub(lambda _: block, content)
    else:
        updated = content.rstrip() + "\n\n" + block + "\n"
    README_PATH.write_text(updated, encoding="utf-8", newline="\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--render", action="store_true", help="Only render board SVG and README block.")
    parser.add_argument("--title", default=os.environ.get("ISSUE_TITLE", ""), help="Issue title command.")
    parser.add_argument("--player", default=os.environ.get("ISSUE_USER", ""), help="GitHub username.")
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "madebyTheja/madebyTheja"))
    parser.add_argument("--write-reply", action="store_true", help="Write reply markdown to game_reply.md.")
    args = parser.parse_args()

    profile = load_profile()
    state = load_state()

    if args.render:
        write_svg(BOARD_SVG, render_board_svg(state, profile["theme"]))
        update_readme(state, args.repo)
        print(f"Rendered {BOARD_SVG.relative_to(ROOT)} and README game block.")
        return

    ok, reply = apply_command(state, args.title, args.player)
    if args.write_reply:
        REPLY_PATH.write_text(reply + "\n", encoding="utf-8", newline="\n")

    if ok:
        save_state(state)
        write_svg(BOARD_SVG, render_board_svg(state, profile["theme"]))
        update_readme(state, args.repo)
        print(f"APPLIED: {reply}")
    else:
        print(f"IGNORED: {reply}")
        # Exit 0 so the workflow cleanly posts the friendly explanation & closes the issue.
        sys.exit(0)


if __name__ == "__main__":
    main()
