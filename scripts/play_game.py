#!/usr/bin/env python3
"""Spider-Grid: minimal Black & Red Tic-Tac-Toe game for the GitHub profile README.

Usage:
  python scripts/play_game.py --render
  python scripts/play_game.py --title "PLAY: MOVE 5" --player "octocat"

Uses Python stdlib + theme.py only.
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
        "last_message": "Click any number below to place X. The bot replies with O.",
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

    for idx in empty:
        board[idx] = "O"
        winner, _ = check_winner(board)
        board[idx] = ""
        if winner == "O":
            return idx

    for idx in empty:
        board[idx] = "X"
        winner, _ = check_winner(board)
        board[idx] = ""
        if winner == "X":
            return idx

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
        state["last_move"] = f"@{player} reset the board"
        state["last_message"] = f"Board reset by @{player}. Click any number below to place X."
        state["history"] = (
            [{"ts": ts, "player": player, "action": "RESET", "result": "New game"}]
            + state.get("history", [])
        )[:8]
        state["updated_at"] = ts
        return True, f"Board reset by @{player}. Pick any square 1-9 on the profile README to start."

    m = MOVE_RE.match(title or "")
    if not m:
        return False, "Unrecognized command. Open an issue titled `PLAY: MOVE 5` (1-9) or `PLAY: RESET`."

    cell_num = int(m.group(1))
    idx = cell_num - 1

    if state["status"] != "playing":
        return False, f"Match already ended (`{state['status']}`). Click **New Game** on the README to restart."

    if state["board"][idx]:
        return False, f"Square **#{cell_num}** is already taken by `{state['board'][idx]}`."

    state["board"][idx] = "X"
    state["last_player"] = player
    state["updated_at"] = ts

    winner, win_line = check_winner(state["board"])
    if winner == "X":
        state["status"] = "x_win"
        state["winner_line"] = win_line
        state["score"]["visitors"] += 1
        state["score"]["games"] += 1
        state["last_move"] = f"@{player} -> #{cell_num} (Win)"
        state["last_message"] = f"@{player} won on #{cell_num}. Click New Game for a rematch."
        state["history"] = (
            [{"ts": ts, "player": player, "action": f"X #{cell_num}", "result": "You won"}]
            + state.get("history", [])
        )[:8]
        return True, f"@{player} won on square **#{cell_num}**. Score: You {state['score']['visitors']} - {state['score']['bot']} Bot."

    if winner == "DRAW":
        state["status"] = "draw"
        state["winner_line"] = None
        state["score"]["draws"] += 1
        state["score"]["games"] += 1
        state["last_move"] = f"@{player} -> #{cell_num} (Draw)"
        state["last_message"] = f"Draw after @{player} played #{cell_num}. Click New Game to rematch."
        state["history"] = (
            [{"ts": ts, "player": player, "action": f"X #{cell_num}", "result": "Draw"}]
            + state.get("history", [])
        )[:8]
        return True, f"Draw after @{player} played square **#{cell_num}**."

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
        state["last_move"] = f"@{player} #{cell_num} / Bot #{bot_num} (Bot win)"
        state["last_message"] = f"Bot won on #{bot_num}. Click New Game to rematch."
        state["history"] = (
            [{"ts": ts, "player": player, "action": f"X #{cell_num}, O #{bot_num}", "result": "Bot won"}]
            + state.get("history", [])
        )[:8]
        return True, f"You played **#{cell_num}**; Bot countered on **#{bot_num}** and won. Score: You {state['score']['visitors']} - {state['score']['bot']} Bot."

    if winner == "DRAW":
        state["status"] = "draw"
        state["winner_line"] = None
        state["score"]["draws"] += 1
        state["score"]["games"] += 1
        state["last_move"] = f"@{player} #{cell_num} / Bot #{bot_num} (Draw)"
        state["last_message"] = f"Draw after Bot filled #{bot_num}. Click New Game to rematch."
        state["history"] = (
            [{"ts": ts, "player": player, "action": f"X #{cell_num}, O #{bot_num}", "result": "Draw"}]
            + state.get("history", [])
        )[:8]
        return True, f"Draw — you played **#{cell_num}**, Bot played **#{bot_num}**."

    state["last_move"] = f"@{player} #{cell_num} / Bot #{bot_num}"
    state["last_message"] = f"@{player} played #{cell_num}; Bot played #{bot_num}. Your turn."
    state["history"] = (
        [{"ts": ts, "player": player, "action": f"X #{cell_num}, O #{bot_num}", "result": "Playing"}]
        + state.get("history", [])
    )[:8]
    return True, f"Move saved: @{player} played **X** on **#{cell_num}**, Bot countered with **O** on **#{bot_num}**. Refresh the profile README in ~15s."


def render_board_svg(state: dict, t: dict) -> str:
    W, H = 1200, 356
    x0, y0, cell, gap = 44, 34, 88, 10
    board = state["board"]
    win_line = state.get("winner_line")
    win_set = set(win_line) if isinstance(win_line, list) else set()

    cells_svg = []
    for i, mark in enumerate(board):
        r, c = divmod(i, 3)
        cx = x0 + c * (cell + gap)
        cy = y0 + r * (cell + gap)
        mx = cx + cell / 2
        my = cy + cell / 2
        is_win = i in win_set

        if mark == "X":
            bg = "#1A080A" if is_win else "#14080A"
            border = t["red"] if is_win else t["red_dim"]
            inner = (
                f'<text x="{cx + 8}" y="{cy + 16}" font-family="{MONO}" font-weight="500" font-size="10" fill="{t["muted"]}">{i + 1}</text>'
                f'<g transform="translate({mx:.1f},{my:.1f})" stroke-linecap="square">'
                f'<path d="M-19,-19 L19,19 M19,-19 L-19,19" stroke="{t["red"]}" stroke-width="6.5"/>'
                f"</g>"
            )
        elif mark == "O":
            bg = "#151519" if is_win else t["space"]
            border = t["white"] if is_win else "#3F3F46"
            inner = (
                f'<text x="{cx + 8}" y="{cy + 16}" font-family="{MONO}" font-weight="500" font-size="10" fill="{t["muted"]}">{i + 1}</text>'
                f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="21" fill="none" stroke="{t["white"]}" stroke-width="6"/>'
            )
        else:
            bg = t["space"]
            border = t["line"]
            inner = (
                f'<text x="{mx:.1f}" y="{my + 8:.1f}" text-anchor="middle" font-family="{MONO}" font-weight="700" font-size="24" fill="#3F3F46">{i + 1}</text>'
            )

        cells_svg.append(
            f'<rect x="{cx}" y="{cy}" width="{cell}" height="{cell}" rx="10" fill="{bg}" stroke="{border}" stroke-width="1.4"/>'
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
            f'<line x1="{lx1:.1f}" y1="{ly1:.1f}" x2="{lx2:.1f}" y2="{ly2:.1f}" stroke="{t["red"]}" stroke-width="10" stroke-linecap="round" stroke-opacity="0.45"/>'
            f'<line x1="{lx1:.1f}" y1="{ly1:.1f}" x2="{lx2:.1f}" y2="{ly2:.1f}" stroke="{t["white"]}" stroke-width="3" stroke-linecap="round"/>'
        )

    status = state.get("status", "playing")
    if status == "playing":
        badge_txt, badge_fill, badge_stroke, badge_text = "YOUR TURN", t["red"], t["red"], t["white"]
    elif status == "x_win":
        badge_txt, badge_fill, badge_stroke, badge_text = "YOU WIN", t["red"], t["red"], t["white"]
    elif status == "o_win":
        badge_txt, badge_fill, badge_stroke, badge_text = "BOT WINS", "none", t["white"], t["white"]
    else:
        badge_txt, badge_fill, badge_stroke, badge_text = "DRAW", "none", t["line"], t["muted"]

    msg_lines = wrap(state.get("last_message", ""), 60)[:2]
    msg_svg = "".join(
        f'<text x="386" y="{144 + i * 24}" font-family="{SANS}" font-weight="500" font-size="17" fill="{t["text"]}">{esc(line)}</text>'
        for i, line in enumerate(msg_lines)
    )

    sc = state.get("score", {"visitors": 0, "bot": 0, "draws": 0, "games": 0})
    cards = [
        ("VISITORS (X)", sc.get("visitors", 0), t["red"]),
        ("BOT (O)", sc.get("bot", 0), t["white"]),
        ("DRAWS", sc.get("draws", 0), "#52525B"),
    ]
    score_svg = []
    for i, (label, val, accent) in enumerate(cards):
        sx = 386 + i * 256
        score_svg.append(
            f'<rect x="{sx}" y="198" width="240" height="78" rx="10" fill="{t["space"]}" stroke="{t["line"]}" stroke-width="1.2"/>'
            f'<rect x="{sx}" y="212" width="3.5" height="50" rx="1.5" fill="{accent}"/>'
            f'<text x="{sx + 18}" y="226" font-family="{MONO}" font-weight="500" font-size="11.5" letter-spacing="1.2" fill="{t["muted"]}">{label}</text>'
            f'<text x="{sx + 18}" y="264" font-family="{SANS}" font-weight="700" font-size="34" letter-spacing="-1" fill="{t["white"]}">{int(val)}</text>'
        )

    last_move = state.get("last_move") or "Waiting for first move"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Tic-Tac-Toe game board">
  <defs>
    <style>{font_css("sg500", "sg700", "mono500", "mono700")}</style>
    <clipPath id="c"><rect width="{W}" height="{H}" rx="14"/></clipPath>
  </defs>
  <g clip-path="url(#c)">
    <rect width="{W}" height="{H}" fill="{t["panel"]}"/>
    <rect x="0" y="0" width="3.5" height="{H}" fill="{t["red"]}"/>

    {"".join(cells_svg)}
    {strike_svg}

    <line x1="352" y1="34" x2="352" y2="322" stroke="{t["line"]}"/>

    <text x="386" y="54" font-family="{MONO}" font-weight="500" font-size="12" letter-spacing="1.4" fill="{t["muted"]}">TIC-TAC-TOE  ·  VS BOT</text>
    <rect x="1044" y="36" width="112" height="24" rx="12" fill="{badge_fill}" stroke="{badge_stroke}" stroke-width="1.2"/>
    <text x="1100" y="52" text-anchor="middle" font-family="{MONO}" font-weight="700" font-size="11" letter-spacing="1" fill="{badge_text}">{badge_txt}</text>

    <text x="386" y="108" font-family="{SANS}" font-weight="700" font-size="44" letter-spacing="-1.4" fill="{t["white"]}">Spider-Grid</text>
    {msg_svg}
    {"".join(score_svg)}

    <text x="386" y="314" font-family="{MONO}" font-weight="500" font-size="12.5" fill="{t["muted"]}">{esc(last_move[:64])}</text>
    <text x="{W - 44}" y="314" text-anchor="end" font-family="{MONO}" font-weight="500" font-size="12.5" fill="{t["muted"]}">Games: {int(sc.get("games", 0))}</text>
  </g>
  <rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="13.5" fill="none" stroke="{t["line"]}" stroke-width="1.5"/>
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
                cell_html = f'<img src="https://img.shields.io/badge/{num}-X-6B1219?style=for-the-badge&amp;labelColor=070709" alt="Square {num}: X" />'
            elif mark == "O":
                cell_html = f'<img src="https://img.shields.io/badge/{num}-O-F4F4F5?style=for-the-badge&amp;labelColor=070709" alt="Square {num}: O" />'
            elif playing:
                url = _issue_url(repo, f"PLAY: MOVE {num}", f"Submit to place X on square #{num}.")
                cell_html = f'<a href="{esc(url)}"><img src="https://img.shields.io/badge/{num}-PLAY-E11D2E?style=for-the-badge&amp;labelColor=0E0F12" alt="Play square {num}" /></a>'
            else:
                cell_html = f'<img src="https://img.shields.io/badge/{num}-CLOSED-242429?style=for-the-badge&amp;labelColor=070709" alt="Square {num}: Closed" />'
            cols.append(f'      <td align="center" width="120">{cell_html}</td>')
        rows.append("    <tr>\n" + "\n".join(cols) + "\n    </tr>")

    reset_url = _issue_url(repo, "PLAY: RESET", "Submit to reset the Spider-Grid board.")

    history_rows = []
    for item in state.get("history", [])[:6]:
        p = esc(item.get("player", "visitor"))
        act = esc(item.get("action", ""))
        res = esc(item.get("result", ""))
        ts = esc(item.get("ts", ""))
        history_rows.append(f"| `{ts}` | @{p} | `{act}` | {res} |")
    if history_rows:
        hist_md = "\n".join(["| Time (UTC) | Player | Move | Outcome |", "| --- | --- | --- | --- |", *history_rows])
    else:
        hist_md = "_No moves yet._"

    lines = [
        START_MARKER,
        '<img src="./assets/generated/game-board.svg" width="100%" alt="Spider-Grid: playable Tic-Tac-Toe board" />',
        "",
        '<div align="center">',
        "",
        "<table>",
        "\n".join(rows),
        "</table>",
        "",
        f'<a href="{esc(reset_url)}"><img src="https://img.shields.io/badge/Reset-New_Game-242429?style=for-the-badge&amp;labelColor=070709" alt="New Game" /></a>',
        "",
        "</div>",
        "",
        "<details>",
        "<summary>How it works &amp; move log</summary>",
        "<br />",
        "",
        "Clicking a square opens a pre-filled GitHub Issue. Submitting it triggers a GitHub Action that validates your move, plays the bot's reply, updates the board SVG, and closes the issue (~15s).",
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
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--title", default=os.environ.get("ISSUE_TITLE", ""))
    parser.add_argument("--player", default=os.environ.get("ISSUE_USER", ""))
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "madebyTheja/madebyTheja"))
    parser.add_argument("--write-reply", action="store_true")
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
        sys.exit(0)


if __name__ == "__main__":
    main()
