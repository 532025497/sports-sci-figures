#!/usr/bin/env python3
"""Shared, deterministic print palette for new sports-sci figures.

No data access or changes to matplotlib global state on import. Run as a script for a JSON bridge to R or Draw.io.
"""

from __future__ import annotations

import json
import re
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from io import BytesIO
from pathlib import Path


@dataclass(frozen=True)
class Style:
    line: str
    band: str
    light: str
    marker: str
    hollow: bool
    dash: str
    reverse_text: str  # background when small white text must sit inside a bar


BLUE = Style("#17558F", "#D0E4F6", "#E9F3FC", "o", True, "-", "#17558F")
ORANGE = Style("#D6600A", "#FADCC5", "#FFF0E2", "s", False, "--", "#BB5005")
GRAY = Style("#485867", "#DFE4E9", "#F1F4F7", "D", True, ":", "#485867")
SECONDARY = Style("#2E73AA", "#D9EBF9", "#F1F7FC", "o", False, "-.", "#2E73AA")
INK = "#151A21"
GRID = "#DCE3E9"
STEEL = "#546474"
COLORS = {"blue": BLUE, "orange": ORANGE, "neutral": GRAY, "secondary": SECONDARY}


def luminance(s):
    """Linearised sRGB relative luminance."""
    if len(s) != 7 or s[0] != "#":
        raise ValueError(s)

    def linear(c):
        c = int(c, 16) / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return sum(w * linear(s[i : i + 2]) for w, i in zip((0.2126, 0.7152, 0.0722), (1, 3, 5)))


def contrast(c, d="#FFFFFF"):
    a, b = sorted((luminance(c), luminance(d)))
    return (b + 0.05) / (a + 0.05)


def gray(c):
    v = luminance(c)
    return round(255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055))


def audit():
    rows = {}
    for name, s in COLORS.items():
        c = [contrast(s.line), contrast(s.reverse_text), contrast(INK, s.light)]
        if (
            c[0] < 3
            or min(c[1:]) < 4.5
            or not luminance(s.line) < luminance(s.band) < luminance(s.light)
        ):
            raise ValueError((name, c))
        rows[name] = dict(
            **asdict(s),
            gray=gray(s.line),
            line_on_white=round(c[0], 3),
            white_on_fill=round(c[1], 3),
        )
    if abs(gray(BLUE.line) - gray(ORANGE.line)) < 35:
        raise ValueError("blue/orange lightness")
    if len({(s.marker, s.hollow, s.dash) for s in COLORS.values()}) != len(COLORS):
        raise ValueError("A role needs a second visual cue.")
    return rows


def fill_for(c, small_white_text=False):
    return c.reverse_text if small_white_text else c.line


def ramp(n, mode="blue"):
    """Paper to colour, or blue–paper–orange. Only diverge around a defined null."""
    if not isinstance(n, int) or n < 2:
        raise ValueError("at least two steps")
    if mode not in ("blue", "orange", "diverging"):
        raise ValueError(mode)
    if mode == "diverging" and n % 2 == 0:
        raise ValueError("include the neutral midpoint")

    def interp(a, b, t):
        return "#" + "".join(
            "%02X" % round((1 - t) * int(a[i : i + 2], 16) + t * int(b[i : i + 2], 16))
            for i in (1, 3, 5)
        )

    if mode == "diverging":
        m = n // 2
        return [interp(BLUE.line, "#FBFCFD", i / m) for i in range(m)] + [
            interp("#FBFCFD", ORANGE.line, i / m) for i in range(m + 1)
        ]
    return [interp(COLORS[mode].light, COLORS[mode].line, i / (n - 1)) for i in range(n)]


def save_svg(fig, path):
    """Write live text and reproducible SVG paths without date or trailing blanks."""
    with BytesIO() as data:
        fig.savefig(data, format="svg", metadata={"Creator": "sports-sci", "Date": None})
        Path(path).write_bytes(re.sub(rb"[ \t]+\n", b"\n", data.getvalue()))


@contextmanager
def journal(font="DejaVu Sans", size=9):
    """Activate before creating axes, scoped to this figure or figure set."""
    import matplotlib as mpl
    from cycler import cycler

    with mpl.rc_context(
        {
            "axes.prop_cycle": cycler(color=[s.line for s in COLORS.values()]),
            "font.family": list(dict.fromkeys([font, "DejaVu Sans"])),
            "font.size": size,
            "text.color": INK,
            "axes.labelcolor": INK,
            "xtick.color": INK,
            "ytick.color": INK,
            "axes.edgecolor": STEEL,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.linewidth": 0.7,
            "hatch.linewidth": 0.48,
            "xtick.labelsize": size - 0.65,
            "ytick.labelsize": size - 0.65,
            "legend.frameon": False,
            "legend.fontsize": size - 0.4,
            "axes.unicode_minus": True,
            "grid.color": GRID,
            "grid.linewidth": 0.46,
            "lines.linewidth": 1.45,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
            "svg.hashsalt": "sports-sci",
            "text.usetex": False,
            "path.simplify": False,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
        }
    ):
        yield


if __name__ == "__main__":
    print(
        json.dumps(
            dict(
                roles=audit(),
                ink=INK,
                grid=GRID,
                sequential=ramp(7),
                diverging=ramp(9, "diverging"),
            ),
            indent=2,
        )
    )
