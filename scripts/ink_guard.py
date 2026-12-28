#!/usr/bin/env python3
"""Compare designated legend keys and guide paths at matched resolution.

Regions use half-open reference pixel coordinates. Score each role independently.
Every nonempty segment must retain colour support. A copied picture, a changed
meaning or incorrect data can still pass this test. Also check paths and tables.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageFilter


def score(reference, candidate, regions):
    if reference.size != candidate.size:
        raise ValueError("matching canvas sizes required")
    ref = reference.convert("RGB")
    out = candidate.convert("RGB")
    rows = []
    keys = set()
    for z in regions:
        key = z["name"]
        if key in keys:
            raise ValueError("duplicate control " + key)
        keys.add(key)
        x0, y0, x1, y1 = box = tuple(map(int, z["box"]))
        if not (0 <= x0 < x1 <= ref.width and 0 <= y0 < y1 <= ref.height):
            raise ValueError("region outside canvas " + key)
        colour = np.array(ImageColor.getrgb(z["color"]), dtype=np.int16)
        axis = {"x": 1, "y": 0}[z.get("split", "y")]
        tol = float(z.get("tolerance", 45))
        radius = int(z.get("radius", 2))
        n = int(z.get("parts", 1))
        limit = float(z.get("recall", 0.8))
        min_pixels = int(z.get("min_pixels", 4))
        if not (
            0 <= radius <= 6
            and 0 <= tol < 160
            and 0 < limit <= 1
            and 0 < n <= max(ref.size)
            and min_pixels >= 1
        ):
            raise ValueError("invalid scoring option")

        def mask(im, box=box, colour=colour, tol=tol):
            rgb = np.asarray(im.crop(box), dtype=np.int16)
            return np.abs(rgb - colour).max(axis=2) <= tol

        def dilate(a, radius=radius):
            if radius == 0:
                return a
            return (
                np.asarray(
                    Image.fromarray(a.astype("uint8")).filter(
                        ImageFilter.MaxFilter(1 + 2 * radius)
                    )
                )
                > 0
            )

        a = mask(ref)
        b = mask(out)
        match = a & dilate(b)
        prec = b & dilate(a)
        parts = []
        for aa, mm in zip(np.array_split(a, n, axis), np.array_split(match, n, axis)):
            parts.append(float(mm.sum() / aa.sum()) if aa.sum() >= min_pixels else None)
        valid = [v for v in parts if v is not None]
        recall = float(match.sum() / max(1, a.sum()))
        precision = float(prec.sum() / max(1, b.sum()))
        issues = []
        if not valid:
            issues.append("insufficient reference support")
        elif any(v is None for v in parts) and not z.get("allow_blank", False):
            issues.append("check empty reference segment")
        if valid and min(valid) < limit:
            issues.append("a segment loses an expected key or line")
        if precision < float(z.get("precision", 0.6)):
            issues.append("unexpected colour away from original")
        rows.append(
            dict(
                name=key,
                box=box,
                hits=[int(a.sum()), int(b.sum())],
                recall=recall,
                precision=precision,
                by_segment=parts,
                issues=issues,
            )
        )
    if not rows:
        raise ValueError("no controls supplied")
    return dict(pass_all=not any(x["issues"] for x in rows), regions=rows)


def from_files(source, generated, spec):
    with Image.open(source) as a, Image.open(generated) as b:
        return score(a, b, json.loads(Path(spec).read_text(encoding="utf-8")))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference")
    p.add_argument("render")
    p.add_argument("regions")
    opt = p.parse_args()
    result = from_files(opt.reference, opt.render, opt.regions)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result["pass_all"] else 1)
