#!/usr/bin/env python3
"""Render a documented set of English panels from frozen aggregate JSON.

Example: python3 -B plot_aggregates.py choice.json --output ./figures --work ./checks
Never runs an analysis. All graphics are vector drawings with real text. A preview
or literature exercise must be kept apart from manuscript files.
"""

import argparse
import hashlib
import json
import os
import re
import warnings
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pypdfium2 as pdf
from bar_fills import BarKey, BarKeyHandler, bar_mode
from check_artwork import inspect
from export_tiff import export
from linked_panels import RIDGE_MARGINS_MM
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.text import Text
from series_checks import grid, label, numbers, require
from sports_palette import COLORS, INK, STEEL, audit, journal, save_svg
from sports_panels import PLOTS


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def unique(pairs):
    d = {}
    for k, v in pairs:
        require(k not in d, "duplicate JSON key " + str(k))
        d[k] = v
    return d


def arranged(spec):
    """Resolve equal-size plots on a physical grid without mutating the source."""
    if "panel_grid" not in spec:
        return spec
    opt = spec["panel_grid"]
    columns = opt["columns"]
    panels = spec["panels"]
    require(type(columns) is int and 1 <= columns <= len(panels), "invalid panel grid columns")
    rows = (len(panels) + columns - 1) // columns
    x, y, w, h = numbers(opt["rect"], "grid rectangle")
    dx, dy = numbers(opt["gap_mm"], "grid gaps")
    width = (w - (columns - 1) * dx) / columns
    height = (h - (rows - 1) * dy) / rows
    require(min(dx, dy) >= 0 and min(width, height) > 0, "invalid panel grid spacing")
    result = []
    for i, p in enumerate(panels):
        require("rect" not in p, "choose either panel_grid or explicit panel rectangles")
        r, c = divmod(i, columns)
        result.append(
            dict(
                p, rect=[x + c * (width + dx), y + (rows - r - 1) * (height + dy), width, height]
            )
        )
    return {k: v for k, v in spec.items() if k != "panel_grid"} | {"panels": result}


def validate(spec):
    spec = arranged(spec)
    require(
        re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,84}", spec["id"]) is not None,
        "portable figure identifier",
    )
    require(
        re.fullmatch(r"(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])", spec["id"], re.IGNORECASE) is None,
        "reserved filename",
    )
    status = spec["status"]
    require(
        status in ("approved_aggregate", "published_table", "digitized", "illustration"),
        "unknown source status",
    )
    require(
        isinstance(spec["source"], str) and spec["source"].strip(), "source and locator required"
    )
    require(
        isinstance(spec["roles"], dict)
        and all(label(k) == k and v in COLORS for k, v in spec["roles"].items()),
        "unknown roles",
    )
    w, h = numbers(spec["size_mm"], "physical size")
    require(30 <= w <= 250 and 30 <= h <= 340, "check physical size")
    panels = spec["panels"]
    require(1 <= len(panels) <= 36, "expected 1-36 panels")
    grid([p["id"] for p in panels], [p["id"] for p in panels], "panel names")
    spans = []
    scales = {}
    key_styles = {}
    opt = spec.get("legend", {})
    if "rect" in opt:
        require(not {"x", "y"}.intersection(opt), "use either legend.rect or legend x/y")
        x, y, m, n = numbers(opt["rect"], "legend rectangle")
        require(0 <= x < x + m <= w and 0 <= y < y + n <= h, "legend outside page")
        spans.append((x, y, x + m, y + n))
    keys = {}
    for p in panels:
        label(p["id"])
        require(p["kind"] in PLOTS, "unsupported component")
        x, y, m, n = numbers(p["rect"], "panel box in mm from bottom left")
        require(0 <= x < x + m <= w and 0 <= y < y + n <= h, "panel outside page")
        left, right = x, x + m
        if p["kind"] == "ridge_forest":
            left -= RIDGE_MARGINS_MM[0]
            right += RIDGE_MARGINS_MM[1]
            require(0 <= left < right <= w, "reserve space for both forest table columns")
        for a, b, c, d in spans:
            require(right <= a or left >= c or y + n <= b or y >= d, "overlapping panel bodies")
        spans.append((left, y, right, y + n))
        if p["kind"] in ("grouped_bar", "scatter"):
            for group in p["series"]:
                style = (
                    (
                        p["kind"],
                        group.get("interval"),
                        bar_mode(p),
                        p["categories"] if bar_mode(p) in ("steps", "ordered") else None,
                    )
                    if p["kind"] == "grouped_bar"
                    else (p["kind"], p.get("alpha", 0.72), p.get("marker_pt", 5))
                )
                k = (p["kind"], group["name"])
                require(
                    key_styles.setdefault(k, style) == style,
                    "same group has inconsistent interval or styling",
                )
        if "share_y" in p:
            key = label(p["share_y"])
            require(
                p["kind"]
                in (
                    "curve", "centile", "survival", "scatter", "grouped_bar", "histogram",
                    "signed_change",
                ),
                "unsupported shared y axis",
            )
            scale = (
                p["ylim"],
                p["yticks"],
                p["ylabel"],
                p.get("ylog", False),
                p.get("yticklabels"),
                p.get("null"),
                n,
            )
            require(
                scales.setdefault(key, scale) == scale,
                "shared y axes differ in range, ticks, units, reference or height",
            )
            if p["kind"] == "signed_change":
                require(
                    scales.setdefault(("change", key), p.get("highlight")) == p.get("highlight"),
                    "shared change panels must highlight the same row",
                )
            if p["kind"] == "grouped_bar":
                cols = (
                    p["categories"],
                    [s["name"] for s in p["series"]],
                    bar_mode(p),
                    p.get("percent", False),
                )
                require(
                    scales.setdefault(("bar", key), cols) == cols,
                    "shared bar ordering or styles differ",
                )
        if p["kind"] == "matrix":
            require("key" in p or "shared_key" in p, "identify the colour scale or shared key")
            k = p.get("shared_key", p.get("keyname"))
            value = [p["scale"], p["range"]]
            require(keys.setdefault(k, value) == value, "inconsistent colour scale")
        if p["kind"] in ("scatter", "grouped_bar") and not p.get("legend", True):
            require(label(p.get("encoding_note")), "identify the groups before hiding the key")
        if p["kind"] in ("curve", "survival") and not p.get("legend", True):
            require(
                p.get("encoding_note") or spec.get("legend"),
                "make series and interval types identifiable",
            )
    for p in panels:
        if "shared_key" in p:
            require(
                any(pp.get("keyname") == p["shared_key"] and "key" in pp for pp in panels),
                "no shared key on the page",
            )
    # Optional cross-panel check. A line linked to a matrix row must
    # represent the same columns, in order, and the same estimates.
    matrices = {p["id"]: p for p in panels if p["kind"] == "matrix"}
    for panel in panels:
        if panel["kind"] != "curve":
            continue
        for series in panel["series"]:
            if "matrix_row" not in series:
                continue
            link = series["matrix_row"]
            matrix = matrices[link["panel"]]
            idx = matrix["rows"].index(link["row"])
            require(
                numbers(matrix["columns"], "column labels") == numbers(series["x"], "linked x"),
                "curve x differs from matrix columns",
            )
            require(
                numbers(matrix["values"][idx], "linked row") == numbers(series["y"], "linked y"),
                "curve estimates differ from matrix row",
            )
    return w, h


def layout(spec):
    spec = arranged(spec)
    w, h = validate(spec)
    fig = Figure(figsize=(w / 25.4, h / 25.4), dpi=160)
    FigureCanvasAgg(fig)
    roles = spec["roles"]
    checks = {}
    legend = {}
    legend_types = {}
    for i, p in enumerate(spec["panels"]):
        x, y, m, n = p["rect"]
        ax = fig.add_axes((x / w, y / h, m / w, n / h), label=p["id"])
        data, handles = PLOTS[p["kind"]](ax, p, roles, f"g{i + 1}_")
        for tag, entry in data.items():
            xy = ax.transData.transform(entry["points"]) * 72 / fig.dpi
            xy[:, 1] = h * 72 / 25.4 - xy[:, 1]
            checks[tag] = dict(entry, points=xy.round(5).tolist())
        if p.get("title"):
            tid = label(p["title"])
            if len(spec["panels"]) > 1 and not p.get("no_letter"):
                tid = p["id"] + "    " + tid
            ax.set_title(tid, loc="left", pad=p.get("pad", 8), fontweight="bold", fontsize=10)
        if p.get("legend", True) and handles:
            for item in handles:
                name = item.get_label()
                channel = "line" if p["kind"] in ("curve", "survival") else p["kind"]
                require(
                    legend_types.setdefault(name, channel) == channel,
                    "one legend entry cannot describe different marks",
                )
                legend.setdefault(name, item)
    opt = spec.get("legend", {})
    reserved = opt.get("rect")
    guide = None
    if reserved:
        require(legend, "reserved legend has no entries")
    if legend:
        cols = opt.get("columns", len(legend))
        require(type(cols) is int and cols > 0, "invalid number of legend columns")
        if reserved:
            left, bottom, width, height = reserved
            anchor = ((left + width / 2) / w, (bottom + height / 2) / h)
        else:
            anchor = (opt.get("x", 0.5), opt.get("y", 0.994))
        guide = fig.legend(
            handles=list(legend.values()),
            handler_map={BarKey: BarKeyHandler()},
            loc="center" if reserved else "upper center",
            bbox_to_anchor=anchor,
            ncols=cols,
            borderaxespad=0,
            handlelength=2.05,
            columnspacing=1.85,
            handletextpad=0.65,
        )
    for t in spec.get("notes", []):
        fig.text(
            t["at"][0] / w,
            t["at"][1] / h,
            label(t["text"]),
            fontsize=t.get("size", 8.5),
            color=INK,
            ha=t.get("ha", "left"),
            va="center",
            weight=t.get("weight", "normal"),
        )
    if spec["status"] != "approved_aggregate":
        note = {
            "published_table": "Published aggregate data",
            "digitized": "Digitized figure data",
            "illustration": "Illustrative data only",
        }[spec["status"]]
        if spec.get("credit"):
            note += "   •   " + label(spec["credit"])
        fig.text(0.018, 4.1 / h, note, ha="left", va="center", fontsize=7.8, color=STEEL)
    fig.canvas.draw()
    # Detect clipped or colliding text before publishing. EPS-to-PDF font substitutions
    # and external editor edits need fresh checking after conversion.
    r = fig.canvas.get_renderer()
    boxes = []
    key_box = None
    if guide is not None:
        key_box = guide.get_window_extent(r)
        if reserved:
            mm = 25.4 / fig.dpi
            require(
                key_box.width * mm <= width and key_box.height * mm <= height,
                "legend does not fit reserved rectangle",
            )
        require(
            fig.bbox.contains(*key_box.min) and fig.bbox.contains(*key_box.max),
            "legend outside page",
        )
        require(
            not any(key_box.overlaps(ax.bbox) for ax in fig.axes),
            "legend overlaps data, reserve space outside the axes",
        )
    fig._layout_report = dict(
        panels_mm={p["id"]: p["rect"] for p in spec["panels"]},
        legend_mm=None
        if key_box is None
        else [round(float(v) * 25.4 / fig.dpi, 3) for v in key_box.bounds],
    )
    for txt in fig.findobj(Text):
        if not txt.get_visible() or not txt.get_text().strip():
            continue
        s = label(txt.get_text())
        if txt.axes and txt.axes.axison is False:
            continue
        bb = txt.get_window_extent(r)
        if key_box is not None and txt not in guide.get_texts():
            require(not key_box.overlaps(bb), "legend overlaps text " + s)
        if txt.get_gid() and re.fullmatch(r"g\d+_b\d+_\d+_label", txt.get_gid()):
            require(bb.y1 <= txt.axes.bbox.y1, "bar labels need more headroom above intervals")
        if txt.get_gid() and re.fullmatch(r"g\d+_change_delta_\d+_label", txt.get_gid()):
            require(
                bb.y0 >= txt.axes.bbox.y0 and bb.y1 <= txt.axes.bbox.y1,
                "expand the vertical limits to include change labels",
            )
        if not bb.width or not bb.height:
            continue
        if (
            bb.x0 < 0
            or bb.y0 < 0
            or bb.x1 > fig.bbox.width + 0.02
            or bb.y1 > fig.bbox.height + 0.02
        ):
            raise ValueError(f"Clipped text {s!r} at {list(bb.extents.round(1))} px")
        for v, b in boxes:
            dx = min(bb.x1, b.x1) - max(bb.x0, b.x0)
            dy = min(bb.y1, b.y1) - max(bb.y0, b.y0)
            if dx > 1.15 and dy > 1.15:
                raise ValueError(f"Overlapping labels {s!r} and {v!r}: {dx:.1f} x {dy:.1f} px")
        boxes.append((s, bb))
    return fig, checks, len(boxes)


def read_svg(path, checks, risk_text=None):
    """Re-read native SVG vertices from artist groups. No bitmap or external artwork."""
    root = ET.parse(path).getroot()
    require(
        not root.findall(".//{*}image") and root.findall(".//{*}text"),
        "native SVG with live labels required",
    )
    index = {el.attrib["id"]: el for el in root.iter() if "id" in el.attrib}
    require(len(index) == sum("id" in el.attrib for el in root.iter()), "nonunique SVG id")
    for tag, s in (risk_text or {}).items():
        require(
            tag in index and "".join(index[tag].itertext()).strip() == s,
            "altered or missing risk count " + tag,
        )
    count = 0
    worst = 0.0

    def distance(a, b):
        # Bidirectional point matching for closed paths with duplicate closing vertices.
        if len(a) == len(b) and np.allclose(a, b, atol=0.00002, rtol=0):
            return float(np.abs(a - b).max())
        if len(a) > 3000 or len(b) > 3000:
            raise ValueError("large vector paths must agree in sequence")
        d = np.max(np.abs(a[:, None, :] - b[None, :, :]), axis=2)
        return float(max(d.min(axis=0).max(), d.min(axis=1).max()))

    for tag, c in checks.items():
        require(tag in index, "missing data group " + tag)
        obj = index[tag]
        paint = ET.tostring(obj, encoding="unicode").lower()
        if c.get("crown"):
            paint_id = tag + "_paint"
            grad = index.get(paint_id)
            require(
                grad is not None
                and grad.tag.endswith("}linearGradient")
                and [grad.get(k) for k in ("x1", "y1", "x2", "y2")] == ["0%", "100%", "0%", "0%"],
                "missing or reversed gradient " + tag,
            )
            require(
                [(s.get("offset"), s.get("stop-color")) for s in grad.findall("{*}stop")]
                == [("0%", c["color"]), ("100%", c["crown"])],
                "changed gradient stops " + tag,
            )
            path_node = obj.find("{*}path")
            require(
                path_node is not None and path_node.get("fill") == f"url(#{paint_id})",
                "wrong gradient reference " + tag,
            )
        elif c.get("hatched") is False:
            require(not re.search(r"fill:\s*url", paint), "unexpected bar pattern " + tag)
        if c.get("hatched"):
            pattern = re.search(r"fill:\s*url\(#([^)]+)\)", paint)
            require(pattern and pattern[1] in index, "missing bar hatch " + tag)
            patch = index[pattern[1]]
            require(
                patch.tag.endswith("}pattern") and patch.findall(".//{*}path"),
                "invalid bar hatch " + tag,
            )
            paint = ET.tostring(patch, encoding="unicode").lower()
        require(
            c["color"].lower() in paint,
            "changed colour " + tag,
        )
        raw = np.array(c["points"])
        if "text" in c:
            require(
                tag + "_label" in index
                and "".join(index[tag + "_label"].itertext()).strip() == c["text"],
                "changed cell label " + tag,
            )
        for label_id, expected in c.get("labels", {}).items():
            require(
                label_id in index and "".join(index[label_id].itertext()).strip() == expected,
                "changed category or count " + label_id,
            )
        if not c.get("only_markers"):
            bits = [el.attrib.get("d", "") for el in obj.iter() if el.tag.endswith("}path")]
            bits += [
                index[el.attrib["{http://www.w3.org/1999/xlink}href"][1:]].get("d", "")
                for el in obj.iter()
                if el.tag.endswith("}use") and "{http://www.w3.org/1999/xlink}href" in el.attrib
            ]
            valid = [s for s in bits if re.fullmatch(r"[MLzZ0-9. \n\te+\-]+", s)]
            require(valid, "no path in " + tag)
            vals = np.array(
                [
                    float(a)
                    for a in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?", valid[0])
                ]
            ).reshape(-1, 2)
            if c.get("fill"):
                refs = [el for el in obj.iter() if el.tag.endswith("}use")]
                if refs:
                    require(len(refs) == 1, "ambiguous fill " + tag)
                    vals += np.array([float(refs[0].get(a, 0)) for a in ("x", "y")])
                err = distance(raw, vals)
            else:
                require(vals.shape == raw.shape, "changed number of coordinates " + tag)
                err = float(np.abs(vals - raw).max())
            require(err < 0.003, f"data position changed in {tag}: {err:.4g} pt")
            worst = max(worst, err)
        if c.get("only_markers") or c.get("markers"):
            loc = np.array(
                [
                    (float(v.get("x")), float(v.get("y")))
                    for v in obj.iter()
                    if v.tag.endswith("}use") and v.get("x") is not None
                ]
            )
            require(
                loc.shape == raw.shape and np.allclose(raw, loc, rtol=0, atol=0.003),
                "marker displacement " + tag,
            )
            worst = max(worst, float(np.abs(loc - raw).max()))
        count += len(raw)
    return dict(
        data_groups=len(checks),
        vertices=count,
        max_error_pt=round(worst, 7),
        editable_text=len(root.findall(".//{*}text")),
        embedded_images=0,
    )


def render(spec, output, work):
    output, work = Path(output), Path(work)
    require(
        output.resolve() != work.resolve()
        and output.resolve() not in work.resolve().parents
        and work.resolve() not in output.resolve().parents,
        "separate output and checks directories",
    )
    validate(spec)
    audit()
    k = spec["id"]
    work.mkdir(parents=True, exist_ok=True)
    report_path = work / (k + ".json")
    gray_path = work / (k + ".gray.png")
    if gray_path.exists():
        require(
            report_path.exists()
            and json.loads(report_path.read_text(encoding="utf-8")).get("gray_sha256")
            == digest(gray_path),
            "existing gray proof changed, use a fresh work directory",
        )
    if report_path.exists():
        previous = json.loads(report_path.read_text(encoding="utf-8"))
        require(
            previous.get("status") == spec["status"],
            "different data status for existing ID, use a separate output and work directory",
        )
    with TemporaryDirectory(dir=work) as td, warnings.catch_warnings():
        warnings.filterwarnings("error", message="Glyph .* missing from font.*")
        td = Path(td)
        a = td / (k + ".pdf")
        b = td / (k + ".svg")
        t = td / (k + ".tif")
        preview = td / (k + ".png")
        with journal(spec.get("font", "DejaVu Sans"), spec.get("font_size", 9)):
            fig, checks, count = layout(spec)
            fig.savefig(a, metadata={"Creator": "sports-sci", "CreationDate": None})
            save_svg(fig, b)
            risk = getattr(fig, "_risk_text", {})
            layout_report = fig._layout_report
            scatter_report = getattr(fig, "_aggregate_counts", {})
            fig.clear()
        mapped = read_svg(b, checks, risk)
        mapped["risk_labels"] = len(risk)
        report = inspect(a, spec.get("min_pt", 7.4))
        require(not report["issues"], ", ".join(report["issues"]))
        tif = export(a, t, 600, work=td)
        with pdf.PdfDocument(a) as doc:
            page = doc[0]
            bitmap = page.render(scale=1430 / page.get_width(), draw_annots=False)
            color = bitmap.to_pil().convert("RGB")
            color.save(preview)
            gray = td / gray_path.name
            color.convert("L").save(gray)
            bitmap.close()
        files = [a, b, t, preview]
        for sub, q in zip(("PDF", "SVG", "TIFF", "preview"), files):
            dest = output / sub / q.name
            require(
                not dest.exists() or report_path.exists(),
                "existing file without a check report, choose a fresh output directory",
            )
            if dest.exists():
                require(
                    dest.is_file() and digest(dest) == previous["sha256"].get(q.name),
                    "existing output changed, use a fresh output directory",
                )
            dest.parent.mkdir(parents=True, exist_ok=True)
            require(
                dest.parent.stat().st_dev == td.stat().st_dev,
                "output and work must be on the same volume",
            )

        summary = dict(
            label_count=count,
            gray_sha256=digest(gray),
            gray_proof=gray.name,
            layout=layout_report,
            scatter=scatter_report,
            pdf=report,
            svg=mapped,
            tiff=tif,
            status=spec["status"],
            source=spec["source"],
            roles=spec["roles"],
            sha256={q.name: digest(q) for q in files},
            spec_sha256=hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest(),
        )
        for sub, q in zip(("PDF", "SVG", "TIFF", "preview"), files):
            dest = output / sub / q.name
            os.replace(q, dest)
        tmp = td / (k + ".json")
        tmp.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(gray, gray_path)
        os.replace(tmp, work / tmp.name)
    return summary


def load_spec(path):
    return json.loads(
        Path(path).read_text(encoding="utf-8-sig"),
        object_pairs_hook=unique,
        parse_constant=lambda v: (_ for _ in ()).throw(ValueError("invalid number " + v)),
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("config", type=Path)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--work", type=Path, required=True)
    a = cli.parse_args()
    try:
        config = load_spec(a.config)
        validate(config)
        require(
            (a.work / (config["id"] + ".json")).resolve() != a.config.resolve(),
            "work report would overwrite the input JSON",
        )
        summary = render(config, a.output, a.work)
        print(json.dumps(summary))
    except (ValueError, KeyError, TypeError, OSError) as err:
        cli.error(str(err))
