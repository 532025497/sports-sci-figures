"""JSON adapters for two linked components and the existing SVG readback checks."""

from linked_layers import (
    BLUE_FILL,
    DARK_BLUE,
    INK,
    MUTED,
    ORANGE_FILL,
    SAND,
    SKY,
    draw_changes,
    draw_ridges,
)
from series_checks import label, ordered, require

# The supplied rectangle describes the numeric axis only. Keep the table inside the page.
RIDGE_MARGINS_MM = (41, 43)


def _ticks(p, axis):
    require(not p.get("xlog") and not p.get("ylog"), "linear scales required")
    limits = ordered(p[axis + "lim"], "limits")
    ticks = ordered(p[axis + "ticks"], "ticks")
    require(
        len(limits) == 2 and limits[0] <= ticks[0] <= ticks[-1] <= limits[1],
        "ticks outside the plotting range",
    )
    require(
        "xticklabels" not in p and "yticklabels" not in p,
        "numeric and category labels are generated from the data",
    )
    return limits, ticks


def _fmt(value, digits):
    require(value == 0 or round(value, digits) != 0, "precision would erase a value")
    return f"{value or 0:.{digits}f}".replace("-", "−")


def ridge_forest(ax, p, roles, prefix):
    """Keep the profile, study marks, estimate and interval independent."""
    limits, ticks = _ticks(p, "x")
    require(p["null"] in ticks, "include the reference tick")
    require(p.get("legend", True), "retain the profile and estimate key")
    digits = p.get("digits", 2)
    require(type(digits) is int and 0 <= digits <= 8, "invalid precision")
    records = p["rows"]
    rows = []
    for r in records:
        require(
            type(r["k"]) is int and r["k"] >= 1 and len(r["marks"]) <= r["k"],
            "check study count and visible marks",
        )
        rows.append((r["name"], r["estimate"], r["lo"], r["hi"], r["profile"], r["marks"]))
    result = draw_ridges(
        ax,
        rows,
        x_limits=limits,
        x_label=p["xlabel"],
        interval_type=p["interval_type"],
        level=p["level"],
        reference=p["null"],
    )
    n = len(rows)
    width, height = p["rect"][2:]
    require(height / (n + 0.54) >= 8.5, "allow more height per outcome")
    ax.set_xticks(ticks, [f"{t:g}".replace("-", "−") for t in ticks])
    ax.set_yticks([])
    ax.set_ylim(0.55, n + 1.09)
    header_bottom = n + 0.68
    line_top = (header_bottom - 0.55) / (n + 1.09 - 0.55)
    result["reference"].set_ydata((0, line_top))
    ax.spines["left"].set_visible(False)
    ax.set_axisbelow(True)
    for tick in ticks:
        if tick != p["null"]:
            ax.axvline(tick, ymax=line_top, lw=0.45, color="#E2E9EF", zorder=0)
    xcols = [-RIDGE_MARGINS_MM[0] / width, -5.0 / width, 1 + 5.0 / width]
    edge = 1 + RIDGE_MARGINS_MM[1] / width
    font = {"color": DARK_BLUE, "weight": "bold"}
    style = {"transform": ax.get_yaxis_transform(), "va": "center", "clip_on": False}
    header = f"Estimate ({p['level']:g}% {p['interval_type']})"
    for x, name, align in zip(
        [*xcols, 0.5],
        ("Outcome", "k", header, "Effect profile"),
        ("left", "right", "left", "center"),
    ):
        ax.text(x, n + 0.93, name, ha=align, **font, **style)
    ax.axhline(
        header_bottom,
        xmin=xcols[0],
        xmax=edge,
        clip_on=False,
        color=DARK_BLUE,
        linewidth=0.85,
        zorder=1,
    )
    data = {}
    for i, (r, normalized, parts) in enumerate(zip(records, result["rows"], result["artists"])):
        name, mid, lo, hi, profile, marks = normalized
        root = f"{prefix}r{i}_"
        y = n - i
        if i:
            ax.axhline(
                y + 0.68,
                xmin=xcols[0],
                xmax=edge,
                clip_on=False,
                lw=0.5,
                color="#DCE3E9",
                zorder=0,
            )
        values = [_fmt(v, digits) for v in (mid, lo, hi)]
        require(lo == hi or values[1] != values[2], "precision would erase an interval")
        text = f"{values[0]} ({values[1]}, {values[2]})"
        ax.text(xcols[0], y + 0.1, name, ha="left", **style, gid=root + "outcome")
        ax.text(
            xcols[1], y + 0.1, str(r["k"]), ha="right", color=MUTED, **style, gid=root + "k"
        )
        ax.text(xcols[2], y + 0.1, text, ha="left", **style, gid=root + "estimate_label")
        for suffix, artist in parts.items():
            artist.set_gid(root + suffix)
        data[root + "estimate"] = {
            "points": [(mid, y - 0.17)],
            "color": ORANGE_FILL,
            "only_markers": True,
            "text": text,
            "labels": {root + "outcome": name, root + "k": str(r["k"])},
        }
        data[root + "interval"] = {"points": [(lo, y - 0.17), (hi, y - 0.17)], "color": INK}
        if profile:
            boundary = [(x, y + h * 0.54) for x, h in profile]
            data[root + "outline"] = {"points": boundary, "color": DARK_BLUE}
            data[root + "fill"] = {
                "points": boundary + [(x, y) for x, h in reversed(profile)],
                "color": SKY,
                "fill": True,
            }
        if marks:
            data[root + "ticks"] = {
                "points": [(v, y + 0.025) for v in marks],
                "color": INK,
                "only_markers": True,
            }
    result["reference"].set_gid(prefix + "ref")
    data[prefix + "ref"] = {
        "points": [(p["null"], t) for t in (0.55, header_bottom)],
        "color": MUTED,
    }
    return data, result["handles"]


def signed_change(ax, p, roles, prefix):
    """Render ordered, signed team-level changes on a documented linear scale."""
    limits, ticks = _ticks(p, "y")
    require(0 in ticks and p.get("null", 0) == 0, "show the zero baseline")
    require(p.get("aggregate_only") is True, "use aggregate rows only")
    digits = p.get("digits", 1)
    thresholds = p.get("thresholds", [])
    require(not thresholds or p.get("legend", True), "retain threshold labels")
    rows = [(r["name"], r["pre"], r["post"], r["change"]) for r in p["rows"]]
    _, displayed = draw_changes(
        ax,
        rows,
        y_label=p["ylabel"],
        prefix=prefix + "change",
        thresholds=thresholds,
        digits=digits,
        highlight=p.get("highlight"),
    )
    require(
        all(limits[0] <= v <= limits[1] for _, v in thresholds),
        "guide outside the vertical range",
    )
    ax.set_ylim(limits)
    ax.set_yticks(ticks, [f"{t:g}".replace("-", "−") for t in ticks])
    ax.set_xlabel(label(p["xlabel"]))
    ax.set_axisbelow(True)
    ax.grid(axis="y")
    data = {}
    for j, ((name, _, _, v), tick) in enumerate(zip(displayed, ax.get_xticklabels())):
        require(limits[0] <= v <= limits[1], "change outside the vertical range")
        tag = f"{prefix}change_delta_{j}"
        tick.set_gid(tag + "_key")
        x0, x1, y0, y1 = j - 0.35, j + 0.35, min(v, 0), max(v, 0)
        text = f"{v:+.{digits}f}".replace("-", "−") if v else "0"
        base, top = (ORANGE_FILL, SAND) if name == p.get("highlight") else (BLUE_FILL, SKY)
        data[tag] = {
            "points": [(x0, y0), (x1, y0), (x1, y1), (x0, y1)],
            "color": base,
            "crown": top if v else None,
            "fill": True,
            "text": text,
            "labels": {tag + "_key": name},
        }
    handles = ax.get_legend_handles_labels()[0]
    require(len(handles) == len(thresholds), "use visible threshold labels")
    for i, (handle, (_, value)) in enumerate(zip(handles, thresholds, strict=True)):
        tag = f"{prefix}guide_{i}"
        handle.set_gid(tag)
        data[tag] = {"points": [(x, value) for x in ax.get_xlim()], "color": handle.get_color()}
    return data, handles
