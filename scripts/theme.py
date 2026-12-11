"""Shared theme helpers for the madebyTheja profile assets (stdlib only).

Every SVG embeds its own subset fonts as base64 so it renders the same on
GitHub (images are loaded through a proxy and cannot reach external fonts).
"""

from __future__ import annotations

import base64
import json
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / "assets" / "fonts"
PROFILE_PATH = ROOT / "profile.json"

# family alias -> (file, weight, style)
FONTS = {
    "sg500": ("SG", "space-grotesk-latin-500-normal.woff2", 500, "normal"),
    "sg700": ("SG", "space-grotesk-latin-700-normal.woff2", 700, "normal"),
    "serif": ("IS", "instrument-serif-latin-400-italic.woff2", 400, "italic"),
    "mono500": ("JBM", "jetbrains-mono-latin-500-normal.woff2", 500, "normal"),
    "mono700": ("JBM", "jetbrains-mono-latin-700-normal.woff2", 700, "normal"),
    "jp": ("JP", "noto-sans-jp-subset-700.woff2", 700, "normal"),
}

# Font stacks (JP last so kana/kanji fall through to the Japanese subset)
SANS = "SG, JP, 'Segoe UI', system-ui, sans-serif"
SERIF = "IS, Georgia, serif"
MONO = "JBM, JP, ui-monospace, Consolas, monospace"

# Advance widths in em, used to size chips and the ticker
MONO_ADVANCE = 0.6
JP_ADVANCE = 1.0


@lru_cache(maxsize=None)
def _b64(name: str) -> str:
    return base64.b64encode((FONT_DIR / name).read_bytes()).decode("ascii")


def font_css(*keys: str) -> str:
    rules = []
    for key in keys:
        family, file, weight, style = FONTS[key]
        rules.append(
            f"@font-face{{font-family:{family};font-weight:{weight};font-style:{style};"
            f"src:url(data:font/woff2;base64,{_b64(file)}) format('woff2');}}"
        )
    return "\n".join(rules)


def load_profile() -> dict:
    return json.loads(PROFILE_PATH.read_text(encoding="utf-8"))


def esc(text: str) -> str:
    return escape(str(text), {'"': "&quot;"})


def mono_width(text: str, size: float) -> float:
    """Approximate rendered width of monospace text (CJK counted full-width)."""
    width = 0.0
    for ch in text:
        width += JP_ADVANCE if ord(ch) > 0x2E80 else MONO_ADVANCE
    return width * size


def wrap(text: str, limit: int) -> list[str]:
    words, lines, line = text.split(), [], ""
    for word in words:
        candidate = f"{line} {word}".strip()
        if len(candidate) > limit and line:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    return lines


def write_svg(path: Path, svg: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg, encoding="utf-8", newline="\n")
