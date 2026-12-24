#!/usr/bin/env python3
"""Generate the animated Black & Red THEJA Snake SVG (assets/generated/snake.svg).

Replaces the GitHub contribution streak dots with crisp pixel-block letters
spelling THEJA (or profile.json -> identity.name), then routes a real
4-neighbor self-avoiding snake across the grid to eat every letter block.

Uses pure Python stdlib + CSS @keyframes (zero JS in the output SVG so it
animates cleanly inside GitHub README <img> tags).
"""

from __future__ import annotations

import heapq

from theme import MONO, ROOT, esc, font_css, load_profile, write_svg

OUT = ROOT / "assets" / "generated" / "snake.svg"

FONT_5X7: dict[str, list[str]] = {
    "T": [
        "#####",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
    ],
    "H": [
        "#   #",
        "#   #",
        "#   #",
        "#####",
        "#   #",
        "#   #",
        "#   #",
    ],
    "E": [
        "#####",
        "#    ",
        "#    ",
        "#### ",
        "#    ",
        "#    ",
        "#####",
    ],
    "J": [
        "  ###",
        "    #",
        "    #",
        "    #",
        "#   #",
        "#   #",
        " ### ",
    ],
    "A": [
        " ### ",
        "#   #",
        "#   #",
        "#####",
        "#   #",
        "#   #",
        "#   #",
    ],
}


def build_word_grid(word: str) -> tuple[int, int, list[list[tuple[int, int]]], set[tuple[int, int]]]:
    """Return (cols, rows, letters_cells, all_cells) centered on a clean grid."""
    word = word.upper()
    letter_w, letter_h = 5, 7
    letter_gap = 3
    margin_x, margin_y = 4, 1

    word_w = len(word) * letter_w + (len(word) - 1) * letter_gap
    cols = word_w + margin_x * 2
    rows = letter_h + margin_y * 2

    letters: list[list[tuple[int, int]]] = []
    all_cells: set[tuple[int, int]] = set()
    ox = margin_x
    for ch in word:
        glyph = FONT_5X7[ch]
        cells: list[tuple[int, int]] = []
        for ry, row_str in enumerate(glyph):
            for rx, sym in enumerate(row_str):
                if sym == "#":
                    pos = (ox + rx, margin_y + ry)
                    cells.append(pos)
                    all_cells.add(pos)
        letters.append(cells)
        ox += letter_w + letter_gap

    return cols, rows, letters, all_cells


def dijkstra_to_targets(
    start: tuple[int, int],
    start_dir: tuple[int, int],
    targets: set[tuple[int, int]],
    cols: int,
    rows: int,
    recent_body: set[tuple[int, int]],
    avoid_cells: set[tuple[int, int]],
) -> list[tuple[int, int]]:
    """Find a smooth 4-neighbor path from start to the cheapest target cell."""
    pq: list[tuple[float, int, int, int, int]] = [(0.0, start[0], start[1], start_dir[0], start_dir[1])]
    dist: dict[tuple[int, int, int, int], float] = {(start[0], start[1], start_dir[0], start_dir[1]): 0.0}
    prev: dict[tuple[int, int, int, int], tuple[int, int, int, int] | None] = {
        (start[0], start[1], start_dir[0], start_dir[1]): None
    }

    best_state: tuple[int, int, int, int] | None = None
    dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)]

    while pq:
        cost, x, y, dx, dy = heapq.heappop(pq)
        state = (x, y, dx, dy)
        if cost > dist.get(state, float("inf")):
            continue
        if (x, y) in targets and (x, y) != start:
            best_state = state
            break

        for ndx, ndy in dirs:
            nx, ny = x + ndx, y + ndy
            if not (0 <= nx < cols and 0 <= ny < rows):
                continue
            step_cost = 1.0
            if (ndx, ndy) != (dx, dy):
                step_cost += 0.25
            if (ndx, ndy) == (-dx, -dy):
                step_cost += 12.0
            if (nx, ny) in recent_body:
                step_cost += 50.0
            if (nx, ny) in avoid_cells and (nx, ny) not in targets:
                step_cost += 6.0

            nstate = (nx, ny, ndx, ndy)
            ncost = cost + step_cost
            if ncost < dist.get(nstate, float("inf")):
                dist[nstate] = ncost
                prev[nstate] = state
                heapq.heappush(pq, (ncost, nx, ny, ndx, ndy))

    if best_state is None:
        return []

    rev: list[tuple[int, int]] = []
    cur: tuple[int, int, int, int] | None = best_state
    while cur is not None:
        rev.append((cur[0], cur[1]))
        cur = prev[cur]
    rev.reverse()
    return rev[1:]  # exclude start


def plan_snake_path(
    cols: int,
    rows: int,
    letters: list[list[tuple[int, int]]],
    all_cells: set[tuple[int, int]],
) -> tuple[list[tuple[int, int]], dict[tuple[int, int], int]]:
    """Plan a full route entering left, eating T-H-E-J-A, and exiting right."""
    entry_y = rows // 2
    path: list[tuple[int, int]] = [(-2, entry_y), (-1, entry_y), (0, entry_y)]
    cur = (0, entry_y)
    cur_dir = (1, 0)
    remaining = set(all_cells)
    eaten_at: dict[tuple[int, int], int] = {}

    if cur in remaining:
        remaining.remove(cur)
        eaten_at[cur] = len(path) - 1

    for letter_cells in letters:
        letter_targets = {c for c in letter_cells if c in remaining}
        while letter_targets:
            later_cells = remaining - letter_targets
            recent = set(path[-5:])
            seg = dijkstra_to_targets(cur, cur_dir, letter_targets, cols, rows, recent, later_cells)
            if not seg:
                raise RuntimeError(f"Could not pathfind from {cur} to {letter_targets}")
            for step in seg:
                cur_dir = (step[0] - cur[0], step[1] - cur[1])
                cur = step
                path.append(cur)
                if cur in remaining:
                    remaining.remove(cur)
                    letter_targets.discard(cur)
                    eaten_at[cur] = len(path) - 1

    # Exit smoothly off the right edge.
    exit_y = cur[1]
    exit_seg = dijkstra_to_targets(cur, cur_dir, {(cols - 1, exit_y)}, cols, rows, set(path[-5:]), set())
    for step in exit_seg:
        cur = step
        path.append(cur)
    path.append((cols, cur[1]))
    path.append((cols + 1, cur[1]))
    return path, eaten_at


def render_snake_svg(word: str, t: dict) -> str:
    cols, rows, letters, all_cells = build_word_grid(word)
    path, eaten_at = plan_snake_path(cols, rows, letters, all_cells)

    W, H = 1200, 316
    cell, gap = 20, 4
    pitch = cell + gap
    grid_w = cols * pitch - gap
    grid_h = rows * pitch - gap
    x0 = (W - grid_w) / 2
    y0 = 52

    def cx_of(col: int) -> float:
        return x0 + col * pitch + cell / 2

    def cy_of(row: int) -> float:
        return y0 + row * pitch + cell / 2

    # Timing parameters (seamless loop)
    total_dur = 18.0
    t_enter = 0.75
    t_exit = 15.55
    move_dur = t_exit - t_enter
    num_steps = len(path) - 1
    dt = move_dur / num_steps

    # Shared CSS @keyframes for all snake segments (staggered by animation-delay: k * dt)
    kf_lines = [f"0%,{t_enter / total_dur * 100:.3f}%{{transform:translate({cx_of(path[0][0]):.1f}px,{cy_of(path[0][1]):.1f}px)}}"]
    for idx, (col, row) in enumerate(path):
        pct = (t_enter + idx * dt) / total_dur * 100
        kf_lines.append(f"{pct:.3f}%{{transform:translate({cx_of(col):.1f}px,{cy_of(row):.1f}px)}}")
    kf_lines.append(f"100%{{transform:translate({cx_of(path[-1][0]):.1f}px,{cy_of(path[-1][1]):.1f}px)}}")
    snake_kf = "@keyframes snakeMove{" + "".join(kf_lines) + "}"

    # Empty background grid
    bg_cells = []
    for r in range(rows):
        for c in range(cols):
            rx = x0 + c * pitch
            ry = y0 + r * pitch
            bg_cells.append(
                f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{cell}" height="{cell}" rx="4" '
                f'fill="#14151A" stroke="#1E1F27" stroke-width="0.8"/>'
            )

    # Letter blocks + exact per-block eat & wave-regen keyframes
    block_css: list[str] = []
    block_rects: list[str] = []
    # Subtle Spider-Red dimensional ramp across rows (brighter top, deep bottom)
    row_colors = ["#FF4D58", "#FF3B47", "#E11D2E", "#E11D2E", "#E11D2E", "#CF1929", "#B91523"]

    ordered_cells = sorted(all_cells, key=lambda pos: (eaten_at[pos], pos[0], pos[1]))
    for bi, (col, row) in enumerate(ordered_cells):
        eat_t = t_enter + eaten_at[(col, row)] * dt
        p_eat = eat_t / total_dur * 100
        p_gone = min(p_eat + 0.55, 89.5)
        # Clean left-to-right regeneration wave after the snake exits
        regen_start_s = 16.55 + (col / cols) * 0.65
        p_reg0 = regen_start_s / total_dur * 100
        p_reg1 = min((regen_start_s + 0.35) / total_dur * 100, 99.2)

        block_css.append(
            f"@keyframes b{bi}{{"
            f"0%,{p_eat:.3f}%{{opacity:1;transform:scale(1)}}"
            f"{p_gone:.3f}%,{p_reg0:.3f}%{{opacity:0;transform:scale(0.22)}}"
            f"{p_reg1:.3f}%,100%{{opacity:1;transform:scale(1)}}}}"
            f".b{bi}{{animation:b{bi} {total_dur:.2f}s ease-out infinite}}"
        )
        rx = x0 + col * pitch
        ry = y0 + row * pitch
        fill = row_colors[min(max(row - 1, 0), len(row_colors) - 1)]
        block_rects.append(
            f'<rect class="lit b{bi}" x="{rx:.1f}" y="{ry:.1f}" width="{cell}" height="{cell}" rx="4" fill="{fill}"/>'
        )

    # Progress bar synced with eating progress
    first_eat = t_enter + min(eaten_at.values()) * dt
    last_eat = t_enter + max(eaten_at.values()) * dt
    bar_css = (
        f"@keyframes prog{{"
        f"0%,{first_eat / total_dur * 100:.3f}%{{transform:scaleX(0);opacity:1}}"
        f"{last_eat / total_dur * 100:.3f}%,90.5%{{transform:scaleX(1);opacity:1}}"
        f"93.5%,100%{{transform:scaleX(0);opacity:0}}}}"
        f".prog{{transform-box:fill-box;transform-origin:left center;animation:prog {total_dur:.2f}s linear infinite}}"
    )

    # Snake segments (tail rendered first so head sits cleanly on top)
    seg_specs = [
        (6, 10, 3, "#4C0E14", False),
        (5, 12, 4, "#7F151E", False),
        (4, 14, 4, "#991B1B", False),
        (3, 16, 5, "#C81927", False),
        (2, 17, 5, "#E11D2E", False),
        (1, 18, 5, "#FF4D58", False),
        (0, 20, 6, "#FAFAFA", True),
    ]
    seg_css: list[str] = []
    seg_nodes: list[str] = []
    for k, size, rx, color, is_head in seg_specs:
        half = size / 2
        delay = k * dt
        seg_css.append(f".s{k}{{animation:snakeMove {total_dur:.2f}s linear {delay:.3f}s infinite backwards}}")
        if is_head:
            seg_nodes.append(
                f'<g class="seg s{k}">'
                f'<rect x="{-half:.1f}" y="{-half:.1f}" width="{size}" height="{size}" rx="{rx}" fill="{color}"/>'
                f'<polygon points="0,-5 5,0 0,5 -5,0" fill="{t["red"]}"/>'
                f"</g>"
            )
        else:
            seg_nodes.append(
                f'<g class="seg s{k}">'
                f'<rect x="{-half:.1f}" y="{-half:.1f}" width="{size}" height="{size}" rx="{rx}" fill="{color}"/>'
                f"</g>"
            )

    bar_w = grid_w
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Animated Black and Red Snake eating the pixel name {esc(word.upper())}">
  <defs>
    <style>
{font_css("mono500", "mono700")}
      .lit{{transform-box:fill-box;transform-origin:center}}
      .seg{{will-change:transform}}
      {snake_kf}
      {"".join(block_css)}
      {"".join(seg_css)}
      {bar_css}
      @media (prefers-reduced-motion: reduce){{
        .lit,.prog{{animation:none}}
        .seg{{display:none}}
      }}
    </style>
    <clipPath id="frame"><rect width="{W}" height="{H}" rx="14"/></clipPath>
    <clipPath id="gridClip"><rect x="{x0 - 8:.1f}" y="{y0 - 6:.1f}" width="{grid_w + 16:.1f}" height="{grid_h + 12:.1f}" rx="8"/></clipPath>
  </defs>

  <g clip-path="url(#frame)">
    <rect width="{W}" height="{H}" fill="{t["panel"]}"/>
    <rect x="0" y="0" width="3.5" height="{H}" fill="{t["red"]}"/>

    <!-- Minimal top labels -->
    <text x="{x0:.1f}" y="32" font-family="{MONO}" font-weight="700" font-size="11.5" letter-spacing="1.6" fill="{t["muted"]}">SNAKE  ·  <tspan fill="{t["white"]}">{esc(word.upper())}</tspan></text>
    <text x="{x0 + grid_w:.1f}" y="32" text-anchor="end" font-family="{MONO}" font-weight="500" font-size="11.5" letter-spacing="1.2" fill="{t["muted"]}">{len(ordered_cells)} BLOCKS</text>

    <!-- Grid + THEJA blocks + Animated Snake -->
    <g clip-path="url(#gridClip)">
      {"".join(bg_cells)}
      {"".join(block_rects)}
      {"".join(seg_nodes)}
    </g>

    <!-- Bottom progress bar synced to eaten blocks -->
    <rect x="{x0:.1f}" y="286" width="{bar_w:.1f}" height="4" rx="2" fill="#1E1F27"/>
    <rect class="prog" x="{x0:.1f}" y="286" width="{bar_w:.1f}" height="4" rx="2" fill="{t["red"]}"/>
  </g>
  <rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="13.5" fill="none" stroke="{t["line"]}" stroke-width="1.5"/>
</svg>
'''


def main() -> None:
    profile = load_profile()
    word = profile["identity"]["name"]
    svg = render_snake_svg(word, profile["theme"])
    write_svg(OUT, svg)

    cols, rows, letters, all_cells = build_word_grid(word)
    path, eaten_at = plan_snake_path(cols, rows, letters, all_cells)
    print(f"Wrote {OUT.relative_to(ROOT)}: word={word.upper()}, blocks={len(all_cells)}, steps={len(path)-1}, eaten={len(eaten_at)}, bytes={len(svg)}")


if __name__ == "__main__":
    main()
