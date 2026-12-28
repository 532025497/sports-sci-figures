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
from check_artwork import inspect
from export_tiff import export
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.text import Text
from series_checks import grid, label, numbers, require
from sports_palette import COLORS, INK, STEEL, audit, journal
from sports_panels import PLOTS


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def unique(pairs):
    d = {}
    for k, v in pairs:
        require(k not in d, "duplicate JSON key " + str(k))
        d[k] = v
    return d


def validate(spec):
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
    keys = {}
    for p in panels:
        label(p["id"])
        require(p["kind"] in PLOTS, "unsupported component")
        x, y, m, n = numbers(p["rect"], "panel box in mm from bottom left")
        require(0 <= x < x + m <= w and 0 <= y < y + n <= h, "panel outside page")
        for a, b, c, d in spans:
            require(x + m <= a or x >= c or y + n <= b or y >= d, "overlapping panel bodies")
        spans.append((x, y, x + m, y + n))
        if p["kind"] == "matrix":
            require("key" in p or "shared_key" in p, "identify the colour scale or shared key")
            k = p.get("shared_key", p.get("keyname"))
            value = [p["scale"], p["range"]]
            require(keys.setdefault(k, value) == value, "inconsistent colour scale")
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
    w, h = validate(spec)
    fig = Figure(figsize=(w / 25.4, h / 25.4), dpi=160)
    FigureCanvasAgg(fig)
    roles = spec["roles"]
    checks = {}
    legend = {}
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
                legend.setdefault(item.get_label(), item)
    if legend:
        opt = spec.get("legend", {})
        fig.legend(
            handles=list(legend.values()),
            loc="upper center",
            bbox_to_anchor=(opt.get("x", 0.5), opt.get("y", 0.994)),
            ncols=opt.get("columns", len(legend)),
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
    for txt in fig.findobj(Text):
        if not txt.get_visible() or not txt.get_text().strip():
            continue
        s = label(txt.get_text())
        if txt.axes and txt.axes.axison is False:
            continue
        bb = txt.get_window_extent(r)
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
        require(
            c["color"].lower() in ET.tostring(obj, encoding="unicode").lower(),
            "changed colour " + tag,
        )
        raw = np.array(c["points"])
        if "text" in c:
            require(
                tag + "_label" in index
                and "".join(index[tag + "_label"].itertext()).strip() == c["text"],
                "changed cell label " + tag,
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
            fig.savefig(b, metadata={"Creator": "sports-sci", "Date": None})
            risk = getattr(fig, "_risk_text", {})
            fig.clear()
        mapped = read_svg(b, checks, risk)
        mapped["risk_labels"] = len(risk)
        report = inspect(a, spec.get("min_pt", 7.4))
        require(not report["issues"], ", ".join(report["issues"]))
        tif = export(a, t, 600, work=td)
        with pdf.PdfDocument(a) as doc:
            page = doc[0]
            bitmap = page.render(scale=1430 / page.get_width(), draw_annots=False)
            bitmap.to_pil().convert("RGB").save(preview)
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
