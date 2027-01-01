"""Coordinate and consistency checks for linked aggregate panels.

No access to individual records. No smoothing, confidence interval construction,
or testing. Only the change panel sorts its display, preserving the original rows.
"""

import itertools
import math
import re
from collections import Counter
from numbers import Real


def _need(ok, message):
    if not ok:
        raise ValueError(message)


def _number(x):
    _need(
        isinstance(x, Real) and not isinstance(x, bool) and math.isfinite(x),
        "Expected a finite number",
    )
    return float(x)


def _names(seq):
    _need(not isinstance(seq, (str, bytes)), "Expected a sequence of labels")
    a = tuple(seq)
    _need(
        a and all(isinstance(x, str) and x == x.strip() and x for x in a),
        "Empty or invalid key",
    )
    _need(len(a) == len(set(a)), "Duplicate key")
    _need(
        all(not re.search(r"[\x00-\x1f\u3400-\u9fff\ufffd]", x) for x in a),
        "Check the English label or key",
    )
    return a


def flow_layout(left, right, edges, left_span, right_span, gap=4.0):
    """Return slots and paths in caller coordinates. Thickness is conserved.

    Edges are (source, target, weight). A node value is the sum of its links,
    which may represent memberships and need not be a number of people.
    """
    left, right = _names(left), _names(right)
    gap = _number(gap)
    _need(gap >= 0, "Negative gap")
    values, rows, cols = {}, Counter(), Counter()
    for a, b, weight in edges:
        _need(
            a in left and b in right and (a, b) not in values,
            "Duplicate edge or unknown node",
        )
        weight = _number(weight)
        _need(weight > 0, "Require positive edges. Omit zero weights")
        values[a, b] = weight
        rows[a] += weight
        cols[b] += weight
    _need(
        set(rows) == set(left) and set(cols) == set(right),
        "Node without a supplied edge",
    )
    total = _number(sum(rows.values()))
    start, stop = map(_number, left_span)
    start2, stop2 = map(_number, right_span)
    unit = (
        min(
            stop - start - (len(left) - 1) * gap,
            stop2 - start2 - (len(right) - 1) * gap,
        )
        / total
    )
    _need(math.isfinite(unit) and unit > 0, "Insufficient space for gaps")

    def slots(order, sums, first, last):
        heights = {key: sums[key] * unit for key in order}
        room = last - first - total * unit
        pad = room / (len(order) - 1) if len(order) > 1 else 0
        pos = first if len(order) > 1 else first + room / 2
        boxes = {}
        for key in order:
            boxes[key] = (pos, pos + heights[key])
            pos += heights[key] + pad
        return boxes

    source = slots(left, rows, start, stop)
    target = slots(right, cols, start2, stop2)
    ends = {k: box[0] for k, box in target.items()}
    paths = []
    for a in left:
        y = source[a][0]
        for b in right:
            if (a, b) in values:
                thickness = values[a, b] * unit
                paths.append((a, b, y, ends[b], thickness))
                y += thickness
                ends[b] += thickness
        _need(math.isclose(y, source[a][1], abs_tol=1e-8), "Source mismatch")
    for b in right:
        _need(math.isclose(ends[b], target[b][1], abs_tol=1e-8), "Target mismatch")
    return {
        "left": source,
        "right": target,
        "paths": paths,
        "total": total,
        "unit": unit,
        "counts": dict(cols),
        "centres": {k: (a + b) / 2 for k, (a, b) in target.items()},
    }


def bubble_rows(layout, rows):
    """Align exactly one (key, x, colour value, area value) row to each destination."""
    dest = layout["centres"]
    keyed = {}
    for name, x, colour, area in rows:
        _need(name in dest and name not in keyed, "Unknown or repeated bubble row")
        x, colour, area = map(_number, (x, colour, area))
        _need(area > 0, "Area must be positive")
        keyed[name] = (name, dest[name], x, colour, area)
    _need(set(keyed) == set(dest), "Missing bubble row")
    return [keyed[k] for k in dest]


def wave_grid(control, intervention, difference, *, interval_type, tolerance=1e-8):
    """Check three sequences of (x, centre, lower, upper) at identical positions.

    The contrast must be intervention minus control on the displayed scale.
    Its uncertainty is supplied independently, never obtained from the two bands.
    """
    _need(
        interval_type in ("SE", "SD", "CI", "CrI", "PI"),
        "Explicit interval type required",
    )
    tolerance = _number(tolerance)
    _need(tolerance >= 0, "Negative tolerance")
    arrays = []
    for values in (control, intervention, difference):
        data = [tuple(map(_number, row)) for row in values]
        _need(
            len(data) >= 2 and all(len(row) == 4 for row in data),
            "Need x, centre, low and high",
        )
        _need(
            all(a[0] < b[0] for a, b in itertools.pairwise(data)),
            "Grid must strictly increase",
        )
        _need(all(lo <= v <= hi for _, v, lo, hi in data), "Broken interval")
        arrays.append(data)
    a, b, d = arrays
    _need(len(a) == len(b) == len(d), "Different lengths")
    for u, v, w in zip(a, b, d):
        _need(u[0] == v[0] == w[0], "Grid mismatch")
        _need(abs((v[1] - u[1]) - w[1]) <= tolerance, "Contrast or reference mismatch")
    return arrays


def matrix_order(labels, cells, leaves, *, relation="symmetric", tolerance=1e-8):
    """Apply an explicit leaf order to both dimensions. None means missing."""
    labels, leaves = _names(labels), _names(leaves)
    _need(set(labels) == set(leaves), "Leaf labels and matrix differ")
    tolerance = _number(tolerance)
    _need(tolerance >= 0, "Negative tolerance")
    n = len(labels)
    _need(relation in ("symmetric", "antisymmetric"), "Unsupported relation")
    rows = [[_number(x) if x is not None else None for x in row] for row in cells]
    _need(len(rows) == n and all(len(row) == n for row in rows), "Square grid required")
    factor = 1 if relation == "symmetric" else -1
    for i, line in enumerate(rows):
        for j, x in enumerate(line):
            y = rows[j][i]
            _need((x is None) == (y is None), "Missing values do not match")
            if x is not None:
                _need(abs(x - factor * y) <= tolerance, "Wrong matrix relation")
    order = [labels.index(k) for k in leaves]
    return [[rows[i][j] for j in order] for i in order]


def area_radius(value, units_per_area):
    """Return a radius for markers whose *area* is proportional to a quantity."""
    v, scale = map(_number, (value, units_per_area))
    _need(v > 0 and scale > 0, "Positive values required")
    return math.sqrt(_number(v * scale) / math.pi)


# Components use the five shared fill colours. Thin lines and type use darker accents.
BLUE_FILL = "#54A6D8"
ORANGE_FILL = "#FFA64C"
SKY = "#8DC7ED"
SAND = "#EDC68F"
NEUTRAL = "#CDCDCD"
INK = "#151A21"
DARK_BLUE = "#17558F"
DARK_ORANGE = "#A54909"
MUTED = "#485867"
_STYLES = {
    "blue": (BLUE_FILL, DARK_BLUE, "o", "-"),
    "orange": (ORANGE_FILL, DARK_ORANGE, "s", "--"),
    "neutral": (NEUTRAL, MUTED, "D", ":"),
    "secondary": (SKY, "#2E73AA", "^", "-."),
}


def _grid(rows, arity=2, monotone=True):
    data = [tuple(map(_number, row)) for row in rows]
    _need(data and all(len(q) == arity for q in data), "Incomplete positions")
    if monotone:
        _need(
            len(data) >= 2 and all(x[0] < y[0] for x, y in itertools.pairwise(data)),
            "Use an increasing, unique coordinate grid",
        )
    return data


def _extent(values):
    a, b = map(_number, values)
    _need(a < b and math.isfinite(b - a), "Invalid range")
    return a, b


def _aligned(a, b, axis):
    _need(a is not b and a.figure is b.figure, "Use two distinct axes in one figure")
    _need(
        a.get_xscale() == b.get_xscale() == "linear"
        and a.get_yscale() == b.get_yscale() == "linear",
        "Use linear axes",
    )
    bounds = ("y0", "y1") if axis == "y" else ("x0", "x1")
    _need(
        all(
            abs(getattr(a.get_position(), q) - getattr(b.get_position(), q)) < 1e-6
            for q in bounds
        ),
        "Align physical panel bounds before drawing",
    )


def _band_kind(kind, level):
    _need(kind in ("SE", "SD", "CI", "CrI", "PI"), "Specify the interval type")
    if kind in ("SD", "SE"):
        _need(level is None, "An SD or SE band cannot take a confidence level")
        return kind
    level = _number(level)
    _need(1 <= level < 100, "Supply a level in percent (e.g. 95, not 0.95)")
    return f"{level:g}% {kind}"


def draw_wave_pair(
    axes,
    control,
    intervention,
    difference,
    *,
    interval_type,
    y_label,
    x_label,
    level=None,
    names=("Control", "Intervention"),
    tolerance=1e-8,
):
    """Draw matched waves above an independently supplied difference and band.

    Use equal physical x bounds. Each row is (x, estimate, low, high). The
    difference and its own uncertainty must already be on the same scale.
    """
    a, b = axes
    _aligned(a, b, "x")
    names = _names(names)
    _need(len(names) == 2, "Two conditions required")
    _names([x_label])
    _names([y_label])
    title = _band_kind(interval_type, level)
    supplied = wave_grid(
        control,
        intervention,
        difference,
        interval_type=interval_type,
        tolerance=tolerance,
    )
    _need(not a.get_shared_y_axes().joined(a, b), "Allow an independent contrast scale")
    x0, x1 = supplied[0][0][0], supplied[0][-1][0]
    for ax, data, label, color, fill, style in zip(
        (a, a, b),
        supplied,
        names + (names[1] + " − " + names[0],),
        (DARK_BLUE, DARK_ORANGE, DARK_BLUE),
        (SKY, SAND, BLUE_FILL),
        ("--", "-", "-"),
    ):
        x, y, low, high = zip(*data)
        ax.fill_between(x, low, high, color=fill, alpha=0.34, linewidth=0, zorder=1)
        ax.plot(x, y, lw=1.35, color=color, ls=style, label=label, zorder=3)
        ax.set_xlim(x0, x1)
    b.axhline(0, color=MUTED, linewidth=0.75, ls=":", zorder=2)
    a.set_ylabel(y_label)
    b.set_xlabel(x_label)
    b.set_ylabel("Difference")
    a.legend(frameon=False, title="Bands · " + title)
    b.legend(frameon=False, title="Band · " + title)
    return supplied


def draw_marginal(axes, groups, *, y_limits, x_label, y_label):
    """Draw aggregate x/y markers beside supplied marginal profiles.

    groups maps a display key to (colour role, point rows, contour rows).
    A point row is (x, y). A contour row is (y, width). Duplicates remain.
    Both panels share y in data and physical coordinates. No density fitting.
    """
    a, b = axes
    _aligned(a, b, "y")
    _need(not a.get_shared_x_axes().joined(a, b), "Widths need a separate x scale")
    lo, hi = _extent(y_limits)
    _names([x_label])
    _names([y_label])
    keys = _names(groups)
    parsed = {}
    roles = set()
    max_width = 0
    for key in keys:
        role, positions, contour = groups[key]
        _need(role in _STYLES and role not in roles, "Use distinct, known colour roles")
        roles.add(role)
        pts = _grid(positions, monotone=False)
        profile = _grid(contour)
        _need(
            all(lo <= y <= hi for _, y in pts)
            and all(lo <= y <= hi and w >= 0 for y, w in profile),
            "Invalid marginal range",
        )
        _need(any(w > 0 for _, w in profile), "Empty contour")
        max_width = max(max_width, max(w for _, w in profile))
        parsed[key] = role, pts, profile
    for key, (role, pts, profile) in parsed.items():
        fill, line, marker, style = _STYLES[role]
        x, y = zip(*pts)
        a.scatter(
            x,
            y,
            s=19,
            facecolors=fill,
            edgecolors=line,
            linewidths=0.48,
            alpha=0.7,
            marker=marker,
            label=key,
        )
        ypos, widths = zip(*profile)
        b.fill_betweenx(ypos, 0, widths, color=fill, linewidth=0, alpha=0.29)
        b.plot(widths, ypos, lw=1, ls=style, color=line)
    a.set_ylim(lo, hi)
    b.set_ylim(lo, hi)
    b.set_xlim(0, max_width * 1.04)
    b.set_axis_off()
    a.set_xlabel(x_label)
    a.set_ylabel(y_label)
    a.legend(frameon=False)
    return parsed


def ordered_changes(records, *, tolerance=1e-8):
    """Keep display order separate from identity for aggregate paired changes.

    Each record is (key, pre, post, supplied change). Equal changes preserve
    input order. A tie never authorizes assignment to an unknown identity.
    """
    tolerance = _number(tolerance)
    _need(tolerance >= 0, "Negative tolerance")
    rows = []
    for name, pre, post, change in records:
        pre, post, change = map(_number, (pre, post, change))
        _need(abs(post - pre - change) <= tolerance, "Delta is not post minus pre")
        rows.append((name, pre, post, change))
    _names(r[0] for r in rows)
    return rows, sorted(rows, key=lambda r: -r[3])


def draw_flow_bubbles(
    axes,
    left,
    right,
    edges,
    rows,
    *,
    x_label,
    color_label,
    area_label,
    color_range,
    area_is_count=False,
    gap=1.1,
    max_area=128,
):
    """Render two keyed panels. Edges encode positive magnitudes.

    Return a scatter handle for a colour bar and area legend, and the checked
    layout. Add a colour bar in a reserved axis so the rows stay aligned.
    """
    from matplotlib.colors import LinearSegmentedColormap, Normalize
    from matplotlib.patches import PathPatch, Rectangle
    from matplotlib.path import Path

    a, b = axes
    _aligned(a, b, "y")
    _need(not a.get_shared_x_axes().joined(a, b), "Use independent x scales")
    _names([x_label])
    _names([color_label])
    _names([area_label])
    _need(type(area_is_count) is bool, "Declare how marker area is related to flow")
    left, right = _names(left), _names(right)
    layout = flow_layout(left, right, edges, (0, 100), (0, 100), gap)
    values = bubble_rows(layout, rows)
    lo, hi = _extent(color_range)
    max_area = _number(max_area)
    _need(
        max_area > 0 and all(lo <= t[3] <= hi for t in values), "Invalid bubble scale"
    )
    if area_is_count:
        _need(
            all(
                math.isclose(s, layout["counts"][k], rel_tol=1e-10)
                for k, _, _, _, s in values
            ),
            "Bubble and terminal totals differ",
        )
    largest = max(t[4] for t in values)
    cmap = LinearSegmentedColormap.from_list(
        "intensity", [SAND, ORANGE_FILL, DARK_ORANGE]
    )
    norm = Normalize(lo, hi, clip=False)
    c = Path.CURVE4
    for _, _, u, v, h in layout["paths"]:
        vertices = [
            (0, u),
            (0.43, u),
            (0.57, v),
            (1, v),
            (1, v + h),
            (0.57, v + h),
            (0.43, u + h),
            (0, u + h),
            (0, u),
        ]
        ribbon = Path(
            vertices, [Path.MOVETO, c, c, c, Path.LINETO, c, c, c, Path.CLOSEPOLY]
        )
        a.add_patch(PathPatch(ribbon, fc=BLUE_FILL, ec="none", alpha=0.34))
    for key, (s, e) in layout["left"].items():
        a.add_patch(Rectangle((-0.035, s), 0.035, e - s, fc=SKY, ec=DARK_BLUE, lw=0.54))
        a.text(-0.063, (s + e) / 2, key, ha="right", va="center")
    for key, (s, e) in layout["right"].items():
        a.add_patch(
            Rectangle((1, s), 0.035, e - s, fc=BLUE_FILL, ec=DARK_BLUE, lw=0.54)
        )
        a.text(1.067, (s + e) / 2, key, ha="left", va="center")
    a.set_xlim(-0.06, 1.08)
    a.set_axis_off()
    for ax in (a, b):
        ax.set_ylim(104, -4)
    b.tick_params(axis="y", labelleft=False, left=False)
    for _, y, _, _, _ in values:
        b.axhline(y, color="#DCE3E9", lw=0.65, zorder=0)
    _, y, x, color, area = zip(*values)
    points = b.scatter(
        x,
        y,
        c=color,
        cmap=cmap,
        norm=norm,
        marker="o",
        s=[max_area * (s / largest) for s in area],
        edgecolors=DARK_ORANGE,
        linewidths=0.55,
        zorder=2,
    )
    b.set_xlabel(x_label)
    b.margins(x=0.15)
    return {
        "layout": layout,
        "rows": values,
        "points": points,
        "color_label": color_label,
        "area_label": area_label,
        "area_per_unit": max_area / largest,
    }


def draw_signed_matrix(
    ax, labels, cells, leaves, *, limit, relation="symmetric", digits=None, missing="NA"
):
    """Plot supplied signed values on a linear scale symmetric about zero.

    Both axes use the same prescribed order. A missing cell is grey, with an
    explicit label. For ratios use the existing log-ratio matrix component.
    """
    from matplotlib.colors import LinearSegmentedColormap, Normalize, to_hex
    from matplotlib.patches import Rectangle
    from sports_palette import contrast

    labels, leaves = _names(labels), _names(leaves)
    limit = _number(limit)
    _need(limit > 0, "Supply a positive absolute limit")
    _names([missing])
    _need(
        digits is None or (type(digits) is int and 0 <= digits <= 10),
        "Invalid decimal precision",
    )
    values = matrix_order(labels, cells, leaves, relation=relation)
    _need(
        all(x is None or abs(x) <= limit for row in values for x in row),
        "Colour range would clip a value",
    )
    if digits is not None:
        _need(
            all(
                x is None or x == 0 or round(x, digits) != 0
                for row in values
                for x in row
            ),
            "Precision would erase a nonzero value",
        )
    pal = LinearSegmentedColormap.from_list(
        "signed",
        [DARK_ORANGE, ORANGE_FILL, SAND, "#FFFFFF", SKY, BLUE_FILL, DARK_BLUE],
        N=1025,
    )
    norm = Normalize(-limit, limit)
    for i, row in enumerate(values):
        for j, x in enumerate(row):
            bg = NEUTRAL if x is None else to_hex(pal(norm(x)))
            ax.add_patch(Rectangle((j, i), 1, 1, fc=bg, ec="#FFFFFF", lw=0.75))
            if x is None:
                text = missing
            elif digits is None:
                text = "0" if x == 0 else str(x).removesuffix(".0")
            else:
                text = f"{0.0 if x == 0 else x:.{digits}f}"
            ink = INK if contrast(INK, bg) >= contrast("#FFFFFF", bg) else "#FFFFFF"
            ax.text(
                j + 0.5,
                i + 0.5,
                text.replace("-", "−"),
                va="center",
                ha="center",
                color=ink,
            )
    n = len(leaves)
    ax.set_xlim(0, n)
    ax.set_ylim(n, 0)
    ax.set_xticks([i + 0.5 for i in range(n)], labels=leaves, rotation=90)
    ax.set_yticks([i + 0.5 for i in range(n)], labels=leaves)
    ax.tick_params(length=0)
    ax.grid(False)
    return {"cells": values, "leaves": leaves, "cmap": pal, "norm": norm}


def draw_ridges(ax, rows, *, x_limits, x_label, interval_type, level, reference=0):
    """Render supplied aggregate profiles with their own pooled estimates.

    A row is (name, centre, lower, upper, profile or None, study marks).
    Profiles contain increasing x values and nonnegative heights. Maximum
    heights are normalised per row. Without a profile draw only the supplied
    estimates and markers. Never infer a distribution from endpoints.
    """
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    _need(interval_type in ("CI", "CrI"), "Pooled interval must be CI or CrI")
    title = _band_kind(interval_type, level)
    _names([x_label])
    lo, hi = _extent(x_limits)
    reference = _number(reference)
    _need(lo <= reference <= hi, "Reference outside display")
    normalized = []
    for key, mid, a, b, profile, dots in rows:
        mid, a, b = map(_number, (mid, a, b))
        _need(lo <= a <= mid <= b <= hi, "Invalid pooled interval")
        dots = [_number(q) for q in dots]
        _need(all(lo <= x <= hi for x in dots), "A study mark would be clipped")
        curve = []
        if profile is not None:
            pts = _grid(profile)
            _need(all(lo <= x <= hi and h >= 0 for x, h in pts), "Invalid profile")
            peak = max(h for _, h in pts)
            _need(peak > 0, "Supply None for an unavailable profile")
            curve = [(x, h / peak) for x, h in pts]
        normalized.append((key, mid, a, b, curve, dots))
    keys = _names(q[0] for q in normalized)
    artists = []
    line = ax.axvline(reference, color=MUTED, linewidth=0.8, ls=":", zorder=1)
    for i, (_, mid, a, b, curve, dots) in enumerate(normalized):
        marks = {}
        artists.append(marks)
        base = len(keys) - i
        if curve:
            x, h = zip(*curve)
            y = [base + 0.54 * height for height in h]
            marks["fill"] = ax.fill_between(x, base, y, color=SKY, alpha=0.74, lw=0, zorder=2)
            (marks["outline"],) = ax.plot(x, y, lw=0.85, color=DARK_BLUE, zorder=3)
        if dots:
            (marks["ticks"],) = ax.plot(
                dots,
                [base + 0.025] * len(dots),
                marker="|",
                ms=4,
                color=INK,
                linestyle="None",
                zorder=4,
            )
        marks["interval"] = ax.hlines(base - 0.17, a, b, color=INK, lw=1.25)
        (marks["estimate"],) = ax.plot(
            mid,
            base - 0.17,
            marker="s",
            ms=5.2,
            mfc=ORANGE_FILL,
            mec=DARK_ORANGE,
            mew=0.6,
            linestyle="None",
            zorder=5,
        )
    ax.set_yticks(list(range(len(keys), 0, -1)), keys)
    ax.set_ylim(0.52, len(keys) + 0.74)
    ax.set_xlim(lo, hi)
    ax.set_xlabel(x_label)
    handles = [
        Line2D(
            [],
            [],
            marker="s",
            color=INK,
            mfc=ORANGE_FILL,
            mec=DARK_ORANGE,
            label="Estimate and " + title,
        )
    ]
    if any(row[4] for row in normalized):
        handles.append(Patch(facecolor=SKY, label="Profile (row-scaled)"))
    if any(row[5] for row in normalized):
        handles.append(
            Line2D(
                [], [], color=INK, marker="|", linestyle="None", label="Study estimates"
            )
        )
    return {"rows": normalized, "handles": handles, "artists": artists, "reference": line}


def draw_changes(
    ax, records, *, y_label, prefix, thresholds=(), digits=1, tolerance=1e-8, highlight=None
):
    """Display signed aggregate changes as native gradients, with named guides.

    Require a unique SVG-safe prefix per axes. Sign is encoded by position.
    Optional thresholds are supplied (label, y) tuples, in the same units.
    A highlighted key follows its row when ranks change. Colour never encodes sign.
    """
    from bar_fills import GradientBar

    _names([y_label])
    _need(
        isinstance(prefix, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", prefix),
        "Use a unique, safe SVG prefix",
    )
    _need(type(digits) is int and 0 <= digits <= 8, "Invalid precision")
    original, ordered = ordered_changes(records, tolerance=tolerance)
    _need(
        ax.name == "rectilinear" and ax.get_xscale() == ax.get_yscale() == "linear",
        "Signed changes require linear Cartesian axes with a zero baseline",
    )
    ids = {
        f"{prefix}_delta_{j}{suffix}"
        for j in range(len(ordered))
        for suffix in ("", "_paint", "_label")
    }
    _need(
        all(item.get_gid() not in ids for item in ax.get_figure().findobj()),
        "Duplicate SVG identifier. Give each panel its own prefix",
    )
    guides = [(label, _number(y)) for label, y in thresholds]
    if guides:
        _names(label for label, _ in guides)
        _need(len(guides) <= 3, "Use at most three explicit guides")
    _need(
        all(v == 0 or round(v, digits) != 0 for *_, v in ordered),
        "Display precision would erase a change",
    )
    vals = [0.0] + [row[3] for row in ordered] + [q for _, q in guides]
    span = max(vals) - min(vals) or 1
    ax.set_ylim(min(vals) - 0.21 * span, max(vals) + 0.21 * span)
    ax.set_xlim(-0.6, len(ordered) - 0.4)
    _need(highlight is None or highlight in {r[0] for r in ordered}, "Unknown highlighted row")
    for j, (key, _, _, v) in enumerate(ordered):
        ax.add_patch(
            GradientBar(
                (j - 0.35, min(0, v)),
                0.7,
                abs(v),
                stops=(ORANGE_FILL, SAND) if key == highlight else (BLUE_FILL, SKY),
                gid=f"{prefix}_delta_{j}",
            )
        )
        text = f"{v:+.{digits}f}" if v else "0"
        ax.annotate(
            text.replace("-", "−"),
            (j, v),
            gid=f"{prefix}_delta_{j}_label",
            weight="bold" if key == highlight else "normal",
            bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.65},
            zorder=5,
            xytext=(0, 4 if v >= 0 else -4),
            textcoords="offset points",
            va="bottom" if v >= 0 else "top",
            ha="center",
            color=INK,
        )
    ax.axhline(0, color=INK, lw=0.8)
    for (label, y), style, c in zip(
        guides, ("--", ":", "-."), (DARK_ORANGE, MUTED, INK)
    ):
        ax.axhline(y, ls=style, color=c, label=label, lw=1.05)
    ax.set_xticks(range(len(ordered)), [row[0] for row in ordered])
    for tick in ax.get_xticklabels():
        if tick.get_text() == highlight:
            tick.set_color(DARK_ORANGE)
            tick.set_weight("bold")
    ax.set_ylabel(y_label)
    return original, ordered


def draw_bubble_trend(
    ax, markers, profile, *, x_label, y_label, weight_label, band_label, max_area=110
):
    """Draw supplied aggregate points with area weights and a supplied trend.

    markers are (x, y, weight). profile is (x, centre, lower, upper).
    The band label must describe the actual source interval.
    """
    _names([x_label])
    _names([y_label])
    _names([weight_label])
    _names([band_label])
    pts = _grid(markers, 3, monotone=False)
    curve = _grid(profile, 4)
    max_area = _number(max_area)
    _need(all(w > 0 for _, _, w in pts) and max_area > 0, "Invalid weights or scale")
    _need(all(low <= mid <= high for _, mid, low, high in curve), "Invalid band")
    x, y, w = zip(*pts)
    tx, ty, lo, hi = zip(*curve)
    scale = max_area / max(w)
    pts_artist = ax.scatter(
        x,
        y,
        s=[q * scale for q in w],
        color=BLUE_FILL,
        edgecolors=DARK_BLUE,
        linewidths=0.65,
        alpha=0.75,
        zorder=3,
    )
    ax.fill_between(tx, lo, hi, color=SAND, lw=0, alpha=0.39, label=band_label)
    ax.plot(tx, ty, color=DARK_ORANGE, lw=1.45, zorder=4)
    for edge in (lo, hi):
        ax.plot(tx, edge, ls=":", color=DARK_ORANGE, lw=0.85)
    ax.set_xlabel(x_label)
    ax.set_ylabel(y_label)
    return {"points": pts_artist, "area_per_unit": scale, "weight_label": weight_label}


def draw_ecdf(ax, groups, *, x_label, y_label="Cumulative proportion"):
    """Render precomputed right-continuous steps, retaining supplied ties.

    groups maps each aggregate group to (colour role, rows). Each row is
    (unique x, cumulative proportion after the jump). No individual records.
    """
    _names([x_label])
    _names([y_label])
    keys = _names(groups)
    prepared = {}
    used = set()
    for name in keys:
        role, rows = groups[name]
        _need(role in _STYLES and role not in used, "Use distinct, known colour roles")
        used.add(role)
        rows = _grid(rows, monotone=False)
        _need(
            all(a[0] < b[0] and a[1] < b[1] for a, b in itertools.pairwise(rows)),
            "Use one increasing jump per unique value",
        )
        _need(
            0 < rows[0][1] <= 1 and rows[-1][1] == 1, "A complete ECDF must end at one"
        )
        prepared[name] = role, rows
    xmin = min(group[1][0][0] for group in prepared.values())
    xmax = max(group[1][-1][0] for group in prepared.values())
    for name, (role, rows) in prepared.items():
        fill, c, marker, style = _STYLES[role]
        x, y = zip(*rows)
        ax.step(
            [xmin, *x, xmax],
            [0, *y, 1],
            where="post",
            ls=style,
            color=c,
            lw=1.1,
            label=name,
        )
        ax.plot(x, y, marker=marker, ms=3.6, ls="None", mfc=fill, mec=c, mew=0.6)
    ax.set_xlabel(x_label)
    ax.set_ylabel(y_label)
    ax.set_ylim(-0.025, 1.025)
    ax.legend(frameon=False)
    return prepared


def vector_colorbar(figure, source, axis, **kwargs):
    """Keep even a dense Matplotlib colour key as paths in PDF and SVG."""
    cb = figure.colorbar(source, cax=axis, **kwargs)
    if cb.solids is not None:
        cb.solids.set_rasterized(False)
        cb.solids.set_edgecolor("face")
    return cb
