#!/usr/bin/env python3
"""Read back a single-page figure PDF and inspect the exported artwork."""

import argparse
import json
import math
import re

import pypdfium2 as pdf
import pypdfium2.raw as api


def inspect(path, min_pt=7.4):
    if not math.isfinite(min_pt) or min_pt <= 0:
        raise ValueError("Provide a positive font size")
    with pdf.PdfDocument(path) as doc:
        if len(doc) != 1:
            raise ValueError("Expected a single page")
        page = doc[0]
        text = page.get_textpage()
        sizes = []
        fonts = set()
        paths = images = 0
        for item in page.get_objects(textpage=text):
            if item.type == api.FPDF_PAGEOBJ_IMAGE:
                images += 1
            elif item.type == api.FPDF_PAGEOBJ_PATH:
                paths += 1
            elif item.type == api.FPDF_PAGEOBJ_TEXT:
                font = item.get_font()
                if not font.is_embedded:
                    fonts.add(font.get_base_name())
                matrix = item.get_matrix()
                sizes.append(item.get_font_size() * math.hypot(matrix.c, matrix.d))
        issues = []
        if not sizes or not text.get_text_bounded().strip():
            issues.append("Missing live PDF text")
        if re.search(r"[\u3400-\u9fff\ufffd]", text.get_text_bounded()):
            issues.append("CJK or replacement character in PDF")
        if sizes and min(sizes) + 1e-4 < min_pt:
            issues.append("Type below supplied minimum")
        if fonts:
            issues.append("Unembedded font")
        if images:
            issues.append("Embedded raster image")
        if not paths:
            issues.append("Missing vector paths")
        return dict(
            figure=path.name,
            native_width_mm=round(page.get_width() * 25.4 / 72, 2),
            smallest_type_pt=round(min(sizes), 2) if sizes else None,
            unembedded_fonts=sorted(fonts),
            raster_count=images,
            vector_paths=paths,
            issues=issues,
        )


if __name__ == "__main__":
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("figure", type=Path)
    parser.add_argument("--min-pt", type=float, default=7.4)
    args = parser.parse_args()
    report = inspect(args.figure, args.min_pt)
    print(json.dumps(report, indent=2))
    raise SystemExit(int(bool(report["issues"])))
