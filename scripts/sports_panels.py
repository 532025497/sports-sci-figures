"""Vector components for approved aggregate series, with no model fitting or imputation.

Use from plot_aggregates.py, or import one component in an existing figure. x, y
are values in data units. Groups are keyed by meaning, never by the order of rows.
"""

import math

import numpy as np
from bar_fills import BarKey, GradientBar, bar_colors, bar_mode
from linked_panels import ridge_forest, signed_change
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.ticker import NullLocator
from series_checks import (
    centiles,
    composition,
    grid,
    interval,
    label,
    numbers,
    ordered,
    require,
    survival,
)
from sports_palette import COLORS, GRAY, INK, STEEL, contrast, ramp


def labels(a):
    a = [label(s) for s in a]
    grid(a, a, "labels")
    return a


def restrict(a, lim, axis):
    require(
        len(lim) == 2 and min(a) >= lim[0] and max(a) <= lim[1],
        axis + " data outside the axis limits",
    )


def axis(ax, p):
    for dim in ("x", "y"):
        limits = ordered(p[dim + "lim"], dim + " limits")
        ticks = ordered(p[dim + "ticks"], dim + " ticks")
        require(len(limits) == 2, "two axis limits required")
        restrict(ticks, limits, dim)
        if p.get(dim + "log"):
            require(limits[0] > 0, "invalid log limits")
            getattr(ax, "set_" + dim + "scale")("log")
        getattr(ax, "set_" + dim + "lim")(*limits)
        getattr(ax, "set_" + dim + "label")(label(p[dim + "label"]), labelpad=4)
        ticktext = p.get(dim + "ticklabels", [f"{i:g}".replace("-", "−") for i in ticks])
        require(len(ticktext) == len(ticks), "different numbers of tick labels and values")
        getattr(ax, "set_" + dim + "ticks")(ticks, labels(ticktext))
        getattr(ax, dim + "axis").set_minor_locator(NullLocator())
    ax.set_axisbelow(True)
    ax.tick_params(width=0.55, length=2.5, pad=3, color=STEEL)
    ax.grid(axis="y")
    if "null" in p:
        restrict([p["null"]], p["ylim"], "null value")
        ax.axhline(p["null"], ls=(0, (3, 2.5)), lw=0.85, c=GRAY.line, zorder=2.3)
    return ax


def key(st, txt, linestyle=None, show_marker=True):
    return Line2D(
        [],
        [],
        color=st.line,
        lw=1.45,
        marker=st.marker if show_marker else "None",
        ms=4.2,
        mec=st.line,
        mfc="white" if st.hollow else st.line,
        ls=linestyle or st.dash,
        label=label(txt),
    )


def trace(ax, x, y, st, ident, *, markers=False, ls=None, step=False, level=4):
    """Record independent data positions for checking the coordinates in the exported SVG."""
    x, y = numbers(x, "x"), numbers(y, "y")
    require(len(x) == len(y), "unmatched trajectory positions")
    restrict(x, ax.get_xlim(), "x")
    restrict(y, ax.get_ylim(), "y")
    ax.plot(
        x,
        y,
        lw=1.42,
        ls=ls or st.dash,
        c=st.line,
        marker=st.marker if markers else None,
        markersize=4.5,
        mfc="white" if st.hollow else st.line,
        mec=st.line,
        mew=1,
        zorder=level,
        drawstyle="steps-post" if step else "default",
        solid_capstyle="round",
        dash_capstyle="round",
        gid=ident,
        clip_on=False,
    )
    if step:
        x, y = np.repeat(x, 2)[1:], np.repeat(y, 2)[:-1]
    return ident, dict(points=list(zip(x, y)), color=st.line, markers=bool(markers))


def band(ax, x, lo, hi, color, ident, *, step=False, alpha=1, layer=1.1):
    a = ordered(x)
    lo, hi = numbers(lo, "lower band"), numbers(hi, "upper band")
    require(
        len(a) == len(lo) == len(hi) and all(lower <= upper for lower, upper in zip(lo, hi)),
        "invalid band",
    )
    restrict(a, ax.get_xlim(), "band x")
    restrict(lo + hi, ax.get_ylim(), "band y")
    ax.fill_between(
        a,
        lo,
        hi,
        step="post" if step else None,
        color=color,
        lw=0,
        alpha=alpha,
        gid=ident,
        zorder=layer,
    )
    if step:
        a, lo, hi = np.repeat(a, 2)[1:], np.repeat(lo, 2)[:-1], np.repeat(hi, 2)[:-1]
    return ident, dict(
        points=list(zip(a, lo)) + list(zip(a[::-1], hi[::-1])), color=color, fill=True
    )


def profiles(ax, p, roles, prefix):
    axis(ax, p)
    spec = p["series"]
    names = labels([s["name"] for s in spec])
    require(
        len({roles[s] for s in names}) == len(names), "two groups use the same visual encoding"
    )
    data = {}
    handles = []
    step = p["kind"] == "survival"
    if "risk" in p:
        require(step and set(names) == set(p["risk"]), "incomplete risk table")
        times = ordered(p["xticks"], "risk times")
        require(times[0] >= 0, "negative follow-up")
        ax.text(
            0,
            -0.32,
            "Number at risk",
            weight="bold",
            va="center",
            transform=ax.transAxes,
            fontsize=8.4,
        )
    for j, s in enumerate(spec):
        tag = prefix + "s" + str(j)
        st = COLORS[roles[s["name"]]]
        x = ordered(s["x"])
        y = numbers(s["y"], "estimate")
        require(len(x) == len(y) >= 2, "at least two estimates needed")
        if step:
            survival(x, y)
            if "risk" in p:
                n = numbers(p["risk"][s["name"]], "at risk")
                require(
                    len(times) == len(n) and times[0] >= x[0] and times[-1] <= x[-1],
                    "risk set times do not align",
                )
                require(
                    all(v.is_integer() and v >= 0 for v in n)
                    and all(a >= b for a, b in zip(n, n[1:])),
                    "invalid closed-cohort risk counts",
                )
                h = -0.425 - j * 0.108
                ax.text(
                    -0.035,
                    h,
                    s["name"],
                    ha="right",
                    va="center",
                    color=INK,
                    fontsize=8.2,
                    transform=ax.transAxes,
                )
                for index, (t, v) in enumerate(zip(times, n)):
                    ax.text(
                        t,
                        h,
                        str(int(v)),
                        ha="center",
                        va="center",
                        transform=ax.get_xaxis_transform(),
                        fontsize=8.2,
                        gid=tag + "_risk" + str(index),
                    )
                ax.figure._risk_text = getattr(ax.figure, "_risk_text", {}) | {
                    tag + "_risk" + str(index): str(int(v)) for index, v in enumerate(n)
                }
        if p.get("zero_group") == "separate":
            require(
                s.get("isolated_zero") is True,
                "a separately modelled zero was connected to the dose curve",
            )
        if any(k in s for k in ("lo", "hi", "interval", "reference", "isolated_zero")):
            require(
                all(k in s for k in ("lo", "hi", "interval")),
                "supply both interval bounds and the interval type",
            )
            z = interval(
                x,
                y,
                s["lo"],
                s["hi"],
                name=s["interval"],
                log=p.get("ylog", False),
                isolated_zero=s.get("isolated_zero", False),
                reference=s.get("reference"),
                proportions=step,
            )
            x, y, lo, hi = z.connected
            aa = band(
                ax,
                x,
                lo,
                hi,
                st.band,
                tag + "_band",
                step=step,
                alpha=1 if len(names) == 1 else 0.69,
            )
            data[aa[0]] = aa[1]
            if z.isolated_zero:
                require(
                    not step and not p.get("xlog"),
                    "an isolated zero requires a separate linear dose group",
                )
                restrict([0], ax.get_xlim(), "zero dose")
                restrict([z.lo[0], z.hi[0]], p["ylim"], "zero interval")
                ax.plot(
                    [0, 0],
                    [z.lo[0], z.hi[0]],
                    color=st.line,
                    marker="_",
                    lw=1.1,
                    ms=4,
                    zorder=4.6,
                    gid=tag + "_zero_limits",
                )
                ax.plot(
                    0,
                    z.y[0],
                    marker=st.marker,
                    color=st.line,
                    ms=4,
                    zorder=5,
                    mfc="white" if st.hollow else st.line,
                    gid=tag + "_zero",
                )
                data[tag + "_zero_limits"] = dict(
                    points=[[0, z.lo[0]], [0, z.hi[0]]], color=st.line
                )
                data[tag + "_zero"] = dict(points=[[0, z.y[0]]], color=st.line, only_markers=True)
            if "reference" in s:
                a, b = s["reference"]
                ax.plot(
                    a,
                    b,
                    marker="o",
                    ms=5.1,
                    mew=1.35,
                    mfc="white",
                    mec=st.line,
                    zorder=6,
                    gid=tag + "_reference",
                )
                data[tag + "_reference"] = dict(points=[[a, b]], color=st.line, only_markers=True)
        m = s.get("markers", not step and len(x) < 15)
        ls = s.get("ls", st.dash if len(names) > 1 else "-")
        k, v = trace(ax, x, y, st, tag, markers=m, ls=ls, step=step, level=4 + j * 0.1)
        data[k] = v
        handles.append(
            key(st, s["name"] + (" (" + s["interval"] + ")" if "interval" in s else ""), ls, m)
        )
    return data, handles


def fan(ax, p, roles, prefix):
    axis(ax, p)
    levels = ordered(p["levels"], "centile levels")
    require(
        len(levels) == 5
        and levels[2] == 50
        and levels[0] + levels[4] == 100
        and levels[1] + levels[3] == 100,
        "need two nested central centile ranges with a common median",
    )
    x = ordered(p["x"])
    rows = p["values"]
    require(len(x) > 1 and len(rows) == 5, "five complete lines required")
    require(
        centiles(dict(zip(levels, rows)), levels=levels) == 5 * len(x),
        "incomplete centile series",
    )
    st = COLORS[roles[p["name"]]]
    d = dict(
        [
            band(ax, x, rows[0], rows[4], st.light, prefix + "outer", layer=1.05),
            band(ax, x, rows[1], rows[3], st.band, prefix + "inner", layer=1.1),
            trace(ax, x, rows[2], st, prefix + "median", ls="-"),
        ]
    )
    ax.grid(False)
    for i in (0, 4):
        ax.plot(x, rows[i], c=st.line, alpha=0.62, lw=0.7, ls=(0, (3, 1.8)))
    for i in (1, 3):
        ax.plot(x, rows[i], c=st.line, lw=0.72, alpha=0.87)
    if p.get("end_labels", True):
        for level, v in zip(levels, rows):
            ax.annotate(
                f"P{level:g}",
                (x[-1], v[-1]),
                xytext=(5, 0),
                textcoords="offset points",
                va="center",
                fontsize=7.9,
                color=INK,
                fontweight="bold" if level == 50 else "normal",
            )
    return d, []


def histogram(ax, p, roles, prefix):
    axis(ax, p)
    edges = ordered(p["edges"], "bin edges")
    n = numbers(p["counts"], "bin counts")
    require(
        len(n) + 1 == len(edges) and all(a.is_integer() and a >= 0 for a in n),
        "integer counts and one more edge than bins required",
    )
    require(sum(n) == p["total"] and sum(n) > 0, "histogram total")
    widths = np.diff(edges)
    require(
        np.allclose(widths, widths[0], rtol=1e-6, atol=1.0e-10),
        "frequency bars require equal-width bins, supply densities for unequal bins",
    )
    restrict(edges, p["xlim"], "bin edges")
    restrict([0, *n], p["ylim"], "bin heights")
    st = COLORS[roles[p["name"]]]
    bars = ax.bar(
        edges[:-1], n, width=widths, align="edge", fc=st.line, ec="white", lw=0.57, zorder=2.15
    )
    for j, bar in enumerate(bars):
        bar.set_gid(prefix + "b" + str(j))
    extra = {}
    if "observed" in p:
        obs = p["observed"]
        restrict([obs], p["xlim"], "observed value")
        c = COLORS[roles[p["obs_name"]]]
        require(c != st, "observed and distribution colours coincide")
        ax.axvline(obs, lw=1.95, color=c.line, zorder=3, gid=prefix + "observed")
        extra[prefix + "observed"] = dict(points=[[obs, v] for v in p["ylim"]], color=c.line)
        side = p.get("label_side", "left")
        require(side in ("left", "right"), "label side")
        ax.annotate(
            label(p["obs_name"]) + " = " + str(obs),
            (obs, 0.89),
            xycoords=("data", "axes fraction"),
            xytext=(-6 if side == "left" else 6, 0),
            textcoords="offset points",
            color=c.reverse_text,
            fontweight="bold",
            ha="right" if side == "left" else "left",
            va="center",
        )
    return {
        prefix + "b" + str(i): dict(
            points=[[a, 0], [b, 0], [b, h], [a, h]], color=st.line, fill=True
        )
        for i, (a, b, h) in enumerate(zip(edges, edges[1:], n))
    } | extra, []


def tile_color(v, mode, limits):
    """Single scale per comparison. A null is never estimated from the data."""
    z = ordered(limits, "colour range")
    require(len(z) == 2 and z[0] <= v <= z[1], "out-of-range colour")
    if mode == "ratio":
        require(
            z[0] > 0 and math.isclose(z[0] * z[1], 1, rel_tol=1e-8),
            "log-symmetric ratio limits around 1 required",
        )
        value = (math.log(v) - math.log(z[0])) / (math.log(z[1]) - math.log(z[0]))
    else:
        require(mode in ("difference", "blue", "orange"), "unknown colour scale")
        if mode == "difference":
            require(
                math.isclose(z[0], -z[1], rel_tol=1e-8),
                "symmetric difference limits around 0 required",
            )
        value = (v - z[0]) / (z[1] - z[0])
    return ramp(129, "diverging" if mode in ("ratio", "difference") else mode)[round(128 * value)]


def tile_text(c):
    ink = max((INK, "#000000", "#FFFFFF"), key=lambda x: contrast(c, x))
    if contrast(INK, c) >= 4.5:
        ink = INK
    require(contrast(ink, c) >= 4.5, "tile label contrast")
    return ink


def tiles(ax, p, roles, prefix):
    x = labels(p["columns"])
    y = labels(p["rows"])
    m, n = len(x), len(y)
    z = p["values"]
    mode = p["scale"]
    limits = p["range"]
    require(
        len(z) == n and all(len(row) == m for row in z),
        "incomplete matrix, supply null for missing cells",
    )
    require(isinstance(p["digits"], int) and 0 <= p["digits"] <= 5, "label precision")
    ax.set_xlim(0, m)
    ax.set_ylim(n, 0)
    ax.set_xticks(np.arange(m) + 0.5, x)
    ax.set_yticks(np.arange(n) + 0.5, y)
    ax.xaxis.tick_top()
    ax.xaxis.set_label_position("top")
    if p.get("xlabel"):
        ax.set_xlabel(label(p["xlabel"]), labelpad=7)
    if p.get("ylabel"):
        ax.set_ylabel(label(p["ylabel"]), labelpad=7)
    ax.tick_params(length=0, pad=4)
    for sp in ax.spines.values():
        sp.set_visible(False)
    points = {}
    for i, row in enumerate(z):
        for j, value in enumerate(row):
            miss = value is None
            c = GRAY.light if miss else tile_color(numbers([value], "cell")[0], mode, limits)
            tag = f"{prefix}r{i}c{j}"
            ax.add_patch(
                Rectangle((j, i), 1, 1, facecolor=c, edgecolor="white", linewidth=1, gid=tag)
            )
            msg = "NA" if miss else f"{value:.{p['digits']}f}".replace("-", "−")
            if not miss and mode == "ratio":
                require(
                    not (float(msg) == 1 and value != 1 and not p.get("allow_rounding_to_null")),
                    "rounding a ratio to its null, increase digits or acknowledge rounding",
                )
            ax.text(
                j + 0.5,
                i + 0.5,
                msg,
                color=tile_text(c),
                ha="center",
                va="center",
                fontsize=p.get("size", 8.55),
                gid=tag + "_label",
            )
            points[tag] = dict(
                points=[[j, i], [j + 1, i], [j + 1, i + 1], [j, i + 1]],
                color=c,
                fill=True,
                text=msg,
            )
    # An actual vector scale bar, including when printed through an SVG editor.
    if "key" in p:
        ticks = ordered(p["key"], "scale legend")
        restrict(ticks, limits, "colour key")
        require(ticks[0] == limits[0] and ticks[-1] == limits[1], "key endpoints")
        if mode in ("ratio", "difference"):
            require((1 if mode == "ratio" else 0) in ticks, "missing null tick on key")
        ax.text(
            0,
            -0.067,
            label(p["keyname"]),
            transform=ax.transAxes,
            ha="left",
            va="center",
            fontsize=8.2,
        )
        x0 = p.get("key_start", 0.32)
        wd = 0.95 - x0
        require(0.08 <= x0 <= 0.68, "key start")
        for i in range(129):
            t = i / 128
            value = (
                limits[0] * (limits[1] / limits[0]) ** t
                if mode == "ratio"
                else limits[0] + (limits[1] - limits[0]) * t
            )
            value = max(limits[0], min(limits[1], value))
            ax.add_patch(
                Rectangle(
                    (x0 + i * wd / 129, -0.08),
                    wd / 129 + 0.00045,
                    0.027,
                    fc=tile_color(value, mode, limits),
                    ec="none",
                    transform=ax.transAxes,
                    clip_on=False,
                )
            )
        for i in ticks:
            t = (
                math.log(i / limits[0]) / math.log(limits[1] / limits[0])
                if mode == "ratio"
                else (i - limits[0]) / (limits[1] - limits[0])
            )
            xx = x0 + wd * t
            ax.plot(
                [xx] * 2, [-0.08, -0.092], c=STEEL, lw=0.55, transform=ax.transAxes, clip_on=False
            )
            ax.text(
                xx,
                -0.107,
                f"{i:g}".replace("-", "−"),
                transform=ax.transAxes,
                ha="center",
                va="top",
                fontsize=8,
            )
    return points, []


def stacks(ax, p, roles, prefix):
    categories = labels(p["categories"])
    groups = labels(p["group_names"])
    rows = p["groups"]
    grid([r["name"] for r in rows], groups, "composition rows")
    require(
        len({roles[k] for k in categories}) == len(categories),
        "composition needs distinguishable groups",
    )
    total = p["total"]
    tol = p.get("tolerance", 1.0e-5)
    require(total in (1, 100), "share scale")
    ax.set_ylim(len(groups) - 0.5, -0.5)
    ax.set_xlim(0, total * (1 + tol / total))
    ax.set_yticks(range(len(groups)), groups)
    ax.set_xticks(np.linspace(0, total, 5), ["0%", "25%", "50%", "75%", "100%"])
    ax.set_xlabel(label(p["xlabel"]))
    ax.tick_params(length=0, pad=4)
    ax.spines[["left", "bottom"]].set_visible(False)
    points = {}
    for r in rows:
        i = groups.index(r["name"])
        grid(list(r["parts"]), categories, "mutually exclusive parts")
        den = [r["parts"][s]["denominator"] for s in categories]
        vals = [r["parts"][s]["value"] for s in categories]
        bounds = composition(
            categories,
            vals,
            denominators=den,
            exclusive=p["exclusive"],
            total=total,
            tolerance=tol,
            composites=r.get("composites"),
        )
        for j, (s, t) in enumerate(zip(bounds, bounds[1:])):
            st = COLORS[roles[categories[j]]]
            tag = f"{prefix}g{i}p{j}"
            c = st.reverse_text if p.get("direct", True) else st.line
            ax.add_patch(Rectangle((s, i - 0.29), t - s, 0.58, fc=c, ec="white", lw=0.8, gid=tag))
            z = dict(
                points=[[s, i - 0.29], [t, i - 0.29], [t, i + 0.29], [s, i + 0.29]],
                color=c,
                fill=True,
            )
            if p.get("direct", True) and t > s:
                digits = p.get("digits", 1)
                text = f"{100 * float(vals[j]) / total:.{digits}f}%"
                outside = (t - s) * ax.bbox.width / total * 72 / ax.figure.dpi < (
                    len(text) * 4.65 + 6
                )
                require(
                    not outside
                    or not (len(categories) > 1 and j > 0 and s - bounds[j - 1] < 0.10 * total),
                    "neighbouring narrow components, use separate panels or turn off direct labels",
                )
                if outside:
                    ax.annotate(
                        text,
                        ((s + t) / 2, i - 0.29),
                        xytext=(0, 2),
                        textcoords="offset points",
                        ha="center",
                        va="bottom",
                        fontsize=8,
                        color=INK,
                        gid=tag + "_label",
                    )
                else:
                    ax.text(
                        (s + t) / 2,
                        i,
                        text,
                        color="white",
                        ha="center",
                        va="center",
                        fontsize=8.4,
                        gid=tag + "_label",
                    )
                z["text"] = text
            points[tag] = z
    handles = [
        Rectangle(
            (0, 0),
            1,
            1,
            fc=(
                COLORS[roles[a]].reverse_text if p.get("direct", True) else COLORS[roles[a]].line
            ),
            label=a,
        )
        for a in categories
    ]
    return points, handles


def pairs(ax, p, roles, prefix):
    names = labels(p["groups"])
    require(
        len(names) == 2 and roles[names[0]] != roles[names[1]], "two distinct groups required"
    )
    labs = labels(p["labels"])
    grid(list(p["values"]), names, "paired rows")
    a, b = (numbers(p["values"][k], k) for k in names)
    require(len(a) == len(b) == len(labs), "incomplete matched pairs")
    p = dict(
        p,
        yticks=list(range(len(labs))),
        yticklabels=labs,
        ylim=[-0.62, len(labs) - 0.38],
        ylabel="Group",
    )
    axis(ax, p)
    ax.set_ylabel("")
    ax.grid(False)
    ax.grid(axis="x")
    ax.set_ylim(p["ylim"][::-1])
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    data = {}
    for i, (u, v) in enumerate(zip(a, b)):
        ax.plot([u, v], [i, i], c="#A8B6C3", lw=1.35, zorder=2)
        delta = abs(u - v) * ax.bbox.width / (p["xlim"][1] - p["xlim"][0]) * 72 / ax.figure.dpi
        for j, t in enumerate((u, v)):
            st = COLORS[roles[names[j]]]
            restrict([t], p["xlim"], "paired value")
            # Concentric marks preserve equal x positions, including exact ties.
            ax.plot(
                t,
                i,
                marker=st.marker,
                ms=7.7
                if st.hollow and delta < 5.5
                else 4.3
                if not st.hollow and delta < 5.5
                else 5,
                mfc="white" if st.hollow else st.line,
                mew=1.12,
                mec=st.line,
                zorder=3 if st.hollow else 4,
                gid=f"{prefix}p{i}s{j}",
            )
            data[f"{prefix}p{i}s{j}"] = dict(points=[[t, i]], color=st.line, only_markers=True)
            if p.get("direct", True):
                left = (u <= v) == (j == 0)
                digits = p.get("digits", 1)
                ax.annotate(
                    f"{t:.{digits}f}",
                    (t, i),
                    xytext=(-6 if left else 6, 0),
                    textcoords="offset points",
                    ha="right" if left else "left",
                    va="center",
                    fontsize=8,
                )
    return data, [key(COLORS[roles[k]], k, linestyle="None") for k in names]


def comparison_groups(panel, roles):
    names = labels([s["name"] for s in panel["series"]])
    require(
        1 <= len(names) <= 4 and all(name in roles for name in names),
        "use one to four named groups with explicit roles",
    )
    require(
        len({roles[k] for k in names}) == len(names), "two groups use the same visual encoding"
    )
    return names


def grouped_bars(ax, p, roles, prefix):
    """Draw from a true zero. Keep the estimate and its two supplied endpoints separate."""
    mode = bar_mode(p)
    groups = comparison_groups(p, roles)
    cats = labels(p["categories"])
    require(
        not p.get("xlog") and not p.get("ylog") and p["ylim"][0] == 0 and 0 in p["yticks"],
        "grouped bars require linear axes starting at zero and a zero tick",
    )
    require(
        not any(k in p for k in ("xlim", "xticks", "xticklabels", "yticklabels", "null")),
        "bar categories and numeric tick values determine their own labels",
    )
    digits = p.get("digits", 1)
    require(type(digits) is int and 0 <= digits <= 5, "bar label precision")
    require(
        type(p.get("percent", False)) is bool,
        "percent must be boolean",
    )
    kinds = {s.get("interval") for s in p["series"]}
    require(len(kinds) == 1, "use the same interval definition for every group")
    x = list(range(len(cats)))
    axis(ax, dict(p, xlim=[-0.5, len(cats) - 0.5], xticks=x, xticklabels=cats))
    # Hatching belongs to the role. It stays fixed if a panel reorders the groups.
    patterns = {"blue": "", "orange": "///", "neutral": "...", "secondary": "\\\\"}
    outlines = {
        "blue": "#123E65",
        "orange": "#783305",
        "neutral": "#26333F",
        "secondary": "#193E5B",
    }
    handles = []
    data = {}
    pitch = 0.78 / len(groups)
    width = pitch * 0.86
    require(
        width * ax.bbox.width * 72 / (ax.figure.dpi * len(cats)) >= 5, "bars too narrow for print"
    )
    for j, s in enumerate(p["series"]):
        name = s["name"]
        role = roles[name]
        st = COLORS[role]
        vals = numbers(s["y"], "bar estimates")
        require(len(vals) == len(cats), "one estimate per category required")
        limits = any(k in s for k in ("lo", "hi", "interval"))
        low = high = vals
        if limits:
            require(
                all(k in s for k in ("lo", "hi", "interval")),
                "supply both interval bounds and the interval type",
            )
            z = interval(x, vals, s["lo"], s["hi"], name=s["interval"])
            low, high = z.lo, z.hi
        restrict(low + high, p["ylim"], "bar or interval")
        if p.get("percent"):
            require(max(high) <= 100, "percentage exceeds 100")
        hatch = patterns[role] if mode == "hatched" else ""
        style = dict(facecolor=st.line, edgecolor=outlines[role], lw=0.6, hatch=hatch)
        caption = name + (" (" + s["interval"] + ")" if limits else "")
        shades = bar_colors(role, mode, len(cats))
        classic = mode in ("hatched", "solid")
        if classic:
            handles.append(Rectangle((0, 0), 1, 1, **style, label=caption))
        else:
            handles.append(BarKey(caption, f"{prefix}b{j}", shades))
        for i, v in enumerate(vals):
            tag = f"{prefix}b{j}_{i}"
            mid = i + (j - (len(groups) - 1) / 2) * pitch
            left, right = mid - width / 2, mid + width / 2
            base, crown = shades[i]
            if classic:
                ax.add_patch(Rectangle((left, 0), width, v, gid=tag, zorder=2, **style))
            else:
                ax.add_patch(GradientBar((left, 0), width, v, stops=shades[i], gid=tag, zorder=2))
            data[tag] = dict(
                points=[[left, 0], [right, 0], [right, v], [left, v]],
                color=base,
                fill=True,
                crown=crown if v > 0 and crown != base else None,
                hatched=bool(hatch),
            )
            if limits:
                cap = width * 0.19
                # A white underlay separates the in-bar section from the fill.
                for suffix, xs, ys in [
                    ("stem", [mid, mid], [low[i], high[i]]),
                    ("lo", [mid - cap, mid + cap], [low[i]] * 2),
                    ("hi", [mid - cap, mid + cap], [high[i]] * 2),
                ]:
                    cid = tag + "_" + suffix
                    if classic:
                        ax.plot(xs, ys, color="white", lw=1.65, zorder=3, solid_capstyle="butt")
                    ink = INK if classic else "#283B4D"
                    ax.plot(
                        xs,
                        ys,
                        color=ink,
                        lw=0.8 if classic else 0.72,
                        zorder=4,
                        gid=cid,
                        solid_capstyle="butt",
                    )
                    data[cid] = dict(points=list(zip(xs, ys)), color=ink)
            if p.get("direct", True):
                text = f"{v:.{digits}f}"
                require(
                    v == 0 or float(text) != 0, "a nonzero bar rounds to zero, increase digits"
                )
                ax.annotate(
                    text,
                    (mid, high[i]),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    color=INK,
                    fontsize=8.2,
                    gid=tag + "_label",
                )
                data[tag]["text"] = text
    return data, handles


def aggregate_scatter(ax, p, roles, prefix):
    """One supplied aggregate per marker, without jitter, fitting or interpolation."""
    require(
        p.get("aggregate_only") is True and label(p.get("unit")),
        "confirm the aggregate unit for scatter",
    )
    comparison_groups(p, roles)
    axis(ax, p)
    alpha, diameter = numbers([p.get("alpha", 0.72), p.get("marker_pt", 5)], "point style")
    require(0.25 <= alpha <= 1 and 2 <= diameter <= 10, "check opacity and marker size")
    handles = []
    data = {}
    positions = set()
    count = 0
    for j, s in enumerate(p["series"]):
        require(
            not any(
                k in obj
                for k in ("lo", "hi", "interval", "fit", "weights", "jitter")
                for obj in (s, p)
            ),
            "scatter accepts unweighted points only",
        )
        st = COLORS[roles[s["name"]]]
        x = numbers(s["x"], "aggregate x")
        y = numbers(s["y"], "aggregate y")
        require(len(x) == len(y), "one y per aggregate x required")
        restrict(x, p["xlim"], "aggregate x")
        restrict(y, p["ylim"], "aggregate y")
        tag = f"{prefix}points{j}"
        positions.update(zip(x, y))
        count += len(x)
        # Constant size within each role. A hollow ring can surround the filled square
        # at the same position. Never displace observations to reveal ties.
        marker_size = diameter * (1.32 if st.hollow else 0.68)
        ax.plot(
            x,
            y,
            ls="none",
            marker=st.marker,
            ms=marker_size,
            markeredgewidth=0.95 if st.hollow else 0.5,
            mec=st.line,
            mfc="none" if st.hollow else st.line,
            alpha=alpha,
            clip_on=False,
            color=st.line,
            gid=tag,
            zorder=3 if st.hollow else 2.8,
        )
        handle = key(st, s["name"], linestyle="None")
        handle.set_markersize(marker_size)
        handle.set_alpha(alpha)
        handles.append(handle)
        data[tag] = dict(points=list(zip(x, y)), color=st.line, only_markers=True)
    ax.figure._aggregate_counts = getattr(ax.figure, "_aggregate_counts", {})
    ax.figure._aggregate_counts[p["id"]] = dict(
        unit=p["unit"], points=count, unique_xy=len(positions), coincident=count - len(positions)
    )
    return data, handles


PLOTS = {
    "ridge_forest": ridge_forest,
    "signed_change": signed_change,
    "grouped_bar": grouped_bars,
    "scatter": aggregate_scatter,
    "curve": profiles,
    "survival": profiles,
    "centile": fan,
    "matrix": tiles,
    "composition": stacks,
    "paired": pairs,
    "histogram": histogram,
}
