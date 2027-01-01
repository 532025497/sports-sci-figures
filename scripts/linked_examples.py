#!/usr/bin/env python3
"""Three self-contained, synthetic plates covering eight linked plotting functions."""

import argparse
from pathlib import Path

from linked_layers import (
    DARK_ORANGE,
    INK,
    draw_bubble_trend,
    draw_changes,
    draw_ecdf,
    draw_flow_bubbles,
    draw_marginal,
    draw_ridges,
    draw_signed_matrix,
    draw_wave_pair,
    vector_colorbar,
)
from matplotlib.cm import ScalarMappable
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from sports_palette import journal, save_svg


def canvas(height):
    f = Figure(figsize=(180 / 25.4, height / 25.4))
    f.text(
        0.035,
        0.014,
        "Synthetic aggregate examples for layout practice.",
        fontsize=7.8,
        color="#485867",
        va="bottom",
    )
    return f


def label(fig, x, y, caption):
    fig.text(x, y, caption, weight="bold", fontsize=9.2, va="center")


def performance():
    fig = canvas(158)
    label(fig, 0.025, 0.965, "a   Group profiles by week")
    a = fig.add_axes((0.104, 0.613, 0.272, 0.27))
    b = fig.add_axes((0.39, 0.613, 0.083, 0.27))
    draw_marginal(
        (a, b),
        {
            "Phase A": (
                "blue",
                [(1, 0.11), (2, 0.14), (3, 0.17), (4, 0.23), (5, 0.37)],
                [
                    (-0.1, 0),
                    (0.0, 0.06),
                    (0.1, 0.38),
                    (0.16, 0.71),
                    (0.23, 0.5),
                    (0.36, 0.28),
                    (0.47, 0),
                ],
            ),
            "Phase B": (
                "orange",
                [(1, 0.31), (2, 0.38), (3, 0.32), (4, 0.46), (5, 0.54)],
                [
                    (0.1, 0),
                    (0.22, 0.06),
                    (0.33, 0.5),
                    (0.38, 0.74),
                    (0.46, 0.48),
                    (0.59, 0.12),
                    (0.66, 0),
                ],
            ),
        },
        y_limits=(-0.1, 0.95),
        x_label="Training week",
        y_label="Standardized change",
    )
    a.set_xticks(range(1, 6))
    a.legend(loc="upper left", borderaxespad=0.1, frameon=False)
    label(fig, 0.52, 0.965, "b   Cumulative distribution")
    draw_ecdf(
        fig.add_axes((0.623, 0.613, 0.344, 0.27)),
        {
            "Phase A": ("blue", [(2, 0.2), (3, 0.4), (4, 0.8), (5, 0.9), (6, 1)]),
            "Phase B": ("orange", [(3, 0.1), (4, 0.3), (5, 0.5), (6, 0.8), (7, 1)]),
        },
        x_label="Active days per week",
    )
    label(fig, 0.025, 0.459, "c   Change by team")
    c = fig.add_axes((0.104, 0.142, 0.352, 0.246))
    draw_changes(
        c,
        [("A", 4, 5.5, 1.5), ("B", 3, 2.5, -0.5), ("C", 2, 4.2, 2.2), ("D", 4, 4, 0)],
        prefix="team",
        y_label="Change (hours/week)",
        thresholds=[("Guide", 0.65)],
    )
    c.legend(loc="upper right", frameon=False)
    label(fig, 0.52, 0.459, "d   Study estimates and trend")
    d = fig.add_axes((0.612, 0.142, 0.353, 0.246))
    res = draw_bubble_trend(
        d,
        [
            (1, -0.1, 1),
            (2, 0.12, 4),
            (3, -0.1, 2),
            (4, 0.2, 3),
            (5, 0.35, 1),
            (6, 0.17, 4),
        ],
        [
            (1, -0.05, -0.25, 0.15),
            (2, 0.01, -0.15, 0.2),
            (3, 0.06, -0.10, 0.24),
            (4, 0.12, -0.06, 0.3),
            (5, 0.17, -0.02, 0.36),
            (6, 0.23, 0, 0.46),
        ],
        x_label="Duration (weeks)",
        y_label="Mean difference",
        weight_label="Weight",
        band_label="95% CI",
        max_area=74,
    )
    d.set_ylim(-0.32, 0.76)
    size_key(d, res, "Weight", [1, 4], loc="upper right", bbox_to_anchor=(1.03, 1.08))
    d.text(0.01, 0.87, "95% CI", transform=d.transAxes, fontsize=7.5, color=DARK_ORANGE)
    return fig


def size_key(ax, res, label, areas, **kwargs):
    handles = [
        Line2D(
            [],
            [],
            ls="None",
            marker="o",
            mfc="white",
            mec=INK,
            mew=0.65,
            markersize=(s * res["area_per_unit"]) ** 0.5,
            label=str(s),
        )
        for s in areas
    ]
    return ax.legend(
        handles=handles,
        ncols=2,
        title=label,
        fontsize=7.5,
        title_fontsize=7.5,
        handletextpad=0.2,
        columnspacing=0.65,
        frameon=False,
        **kwargs,
    )


def waves():
    fig = canvas(162)
    label(fig, 0.035, 0.958, "a   Vertical force across stance")
    top = fig.add_axes((0.139, 0.695, 0.81, 0.2))
    below = fig.add_axes((0.139, 0.449, 0.81, 0.16), sharex=top)
    draw_wave_pair(
        (top, below),
        [
            (0, 0.1, 0, 0.2),
            (20, 1.1, 1.0, 1.2),
            (40, 1.2, 1.0, 1.4),
            (60, 0.9, 0.8, 1.0),
            (80, 0.7, 0.6, 0.8),
            (100, 0, 0, 0),
        ],
        [
            (0, 0.1, 0, 0.2),
            (20, 1.3, 1.2, 1.4),
            (40, 1.5, 1.3, 1.7),
            (60, 0.9, 0.8, 1),
            (80, 0.5, 0.35, 0.65),
            (100, 0, 0, 0),
        ],
        [
            (0, 0, -0.1, 0.1),
            (20, 0.2, 0.06, 0.34),
            (40, 0.3, 0.1, 0.5),
            (60, 0, -0.15, 0.15),
            (80, -0.2, -0.33, -0.07),
            (100, 0, 0, 0),
        ],
        interval_type="SE",
        x_label="Stance (%)",
        y_label="Force (BW)",
    )
    top.tick_params(labelbottom=False)
    below.set_ylabel("Difference (BW)")
    top.legend(
        ncols=2, loc="upper right", title="Bands · SE", fontsize=7.6, title_fontsize=7.6
    )
    below.legend(loc="upper right", title="Band · SE", fontsize=7.6, title_fontsize=7.6)
    label(fig, 0.035, 0.325, "b   Outcome profiles")
    ax = fig.add_axes((0.207, 0.103, 0.748, 0.165))
    out = draw_ridges(
        ax,
        [
            (
                "Peak power",
                0.24,
                0.04,
                0.44,
                [
                    (-0.27, 0),
                    (-0.18, 0.03),
                    (-0.1, 0.1),
                    (0, 0.24),
                    (0.04, 0.4),
                    (0.1, 0.59),
                    (0.16, 0.83),
                    (0.21, 0.95),
                    (0.25, 0.94),
                    (0.31, 0.78),
                    (0.36, 0.66),
                    (0.44, 0.4),
                    (0.49, 0.31),
                    (0.57, 0.15),
                    (0.62, 0.05),
                    (0.67, 0),
                ],
                [-0.02, 0.15, 0.33],
            ),
            ("Sprint speed", 0.1, -0.1, 0.3, None, []),
            (
                "Jump height",
                -0.16,
                -0.33,
                0.01,
                [
                    (-0.63, 0),
                    (-0.55, 0.05),
                    (-0.46, 0.22),
                    (-0.37, 0.59),
                    (-0.32, 0.69),
                    (-0.25, 0.74),
                    (-0.19, 0.69),
                    (-0.13, 0.57),
                    (-0.06, 0.34),
                    (0.02, 0.14),
                    (0.09, 0.04),
                    (0.15, 0),
                ],
                [-0.2, -0.16, 0.01],
            ),
        ],
        x_limits=(-1, 1),
        x_label="Standardized difference",
        interval_type="CI",
        level=95,
    )
    fig.legend(
        handles=out["handles"],
        loc="center right",
        bbox_to_anchor=(0.975, 0.286),
        frameon=False,
        ncols=3,
        fontsize=7.4,
        handletextpad=0.5,
        columnspacing=1.2,
    )
    return fig


def linkage():
    fig = canvas(159)
    label(fig, 0.03, 0.958, "a   Measures linked to movement domains")
    a = fig.add_axes((0.23, 0.58, 0.253, 0.3))
    b = fig.add_axes((0.721, 0.58, 0.205, 0.3))
    out = draw_flow_bubbles(
        (a, b),
        ["Steps", "Cadence", "Walk time", "Effort", "Heart rate", "Pace"],
        ["Activity", "Intensity", "Training"],
        [
            ("Steps", "Activity", 3),
            ("Walk time", "Activity", 2),
            ("Walk time", "Intensity", 1),
            ("Cadence", "Intensity", 3),
            ("Heart rate", "Intensity", 2),
            ("Heart rate", "Training", 1),
            ("Effort", "Training", 1),
            ("Pace", "Training", 1),
        ],
        [
            ("Training", 0.6, 0.7, 3),
            ("Activity", 0.7, 0.8, 5),
            ("Intensity", 0.5, 0.4, 6),
        ],
        x_label="Index",
        area_label="Links",
        color_label="Score",
        color_range=(0, 1),
        area_is_count=True,
        gap=3.0,
        max_area=122,
    )
    b.set_xticks([0.5, 0.6, 0.7])
    cb = vector_colorbar(
        fig,
        out["points"],
        axis=fig.add_axes((0.058, 0.476, 0.244, 0.014)),
        orientation="horizontal",
        ticks=[0, 0.5, 1],
    )
    cb.ax.set_title(out["color_label"], fontsize=8)
    size_key(
        b,
        out,
        out["area_label"],
        [3, 6],
        loc="center",
        bbox_to_anchor=(0.47, 0.475),
        bbox_transform=fig.transFigure,
    )
    label(fig, 0.03, 0.375, "b   Matrix in the supplied leaf order")
    c = fig.add_axes((0.242, 0.139, 0.48, 0.18))
    data = draw_signed_matrix(
        c,
        ["Load", "Speed", "Rest"],
        [[1, 0.25, -0.35], [0.25, 1, None], [-0.35, None, 1]],
        ["Speed", "Load", "Rest"],
        limit=1,
    )
    vector_colorbar(
        fig,
        ScalarMappable(norm=data["norm"], cmap=data["cmap"]),
        axis=fig.add_axes((0.776, 0.139, 0.025, 0.18)),
        ticks=[-1, 0, 1],
        label="Association",
    )
    fig.text(0.865, 0.154, "NA = missing", fontsize=7.5, color="#485867")
    return fig


def render(dest):
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    recipes = {"profiles": performance, "waves": waves, "linked": linkage}
    with journal(font="DejaVu Sans", size=8.2):
        for key, recipe in recipes.items():
            fig = recipe()
            save_svg(fig, dest / (key + ".svg"))
            fig.savefig(dest / (key + ".pdf"), metadata={"Creator": "sports-sci", "CreationDate": None})
            fig.clear()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "destination", type=Path, help="New directory in your project work area"
    )
    args = parser.parse_args()
    if args.destination.exists():
        parser.error("Choose a new directory to avoid overwriting work")
    render(args.destination)
