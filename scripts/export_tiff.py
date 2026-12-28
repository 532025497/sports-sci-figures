#!/usr/bin/env python3
"""Export a one-page vector figure PDF as a lossless, verified print TIFF."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import pypdfium2 as pdf
from PIL import Image, ImageChops


def pixel_digest(image):
    digest = hashlib.sha256()
    for y in range(0, image.height, 256):
        digest.update(image.crop((0, y, image.width, min(y + 256, image.height))).tobytes())
    return digest.hexdigest()


def export(source, target, dpi=600, width_mm=None, color="rgb", description=None, work=None):
    source, target = Path(source), Path(target)
    if target.suffix.lower() not in (".tif", ".tiff") or source.resolve() == target.resolve():
        raise ValueError("Choose a separate .tif or .tiff output.")
    if not isinstance(dpi, int) or dpi <= 0 or color not in ("rgb", "gray"):
        raise ValueError("Choose positive integer dpi and rgb or gray.")
    if width_mm is not None and (not math.isfinite(width_mm) or width_mm <= 0):
        raise ValueError("Print width must be finite and positive.")
    if description and not description.isascii():
        raise ValueError("Use ASCII for the TIFF ImageDescription tag.")
    with pdf.PdfDocument(source) as doc:
        if len(doc) != 1:
            raise ValueError("Expected a single-page PDF.")
        page = doc[0]
        types = {item.type for item in page.get_objects()}
        if pdf.raw.FPDF_PAGEOBJ_IMAGE in types or pdf.raw.FPDF_PAGEOBJ_PATH not in types:
            raise ValueError(
                "Expected a vector-only figure. Check any raster elements separately."
            )
        width_mm = width_mm or page.get_width() * 25.4 / 72
        scale = width_mm * dpi / (25.4 * page.get_width())
        plan = (page.get_width() * scale, page.get_height() * scale)
        if not all(math.isfinite(x) and x >= 1 for x in plan):
            raise ValueError("Invalid output dimensions.")
        if (
            Image.MAX_IMAGE_PIXELS
            and math.ceil(plan[0]) * math.ceil(plan[1]) > Image.MAX_IMAGE_PIXELS
        ):
            raise ValueError("Exceeds the local single-image memory limit. Use tiled export.")
        pix = page.render(scale=scale, draw_annots=False)
        image = pix.to_pil().convert("RGB")
        pix.close()
    if any(abs(a - b) > 1.01 for a, b in zip(plan, image.size)):
        raise RuntimeError("Unexpected physical dimensions.")
    if color == "gray":
        # Only drop redundant channels. Never discard a meaningful color silently.
        red = image.getchannel("R")
        for channel in ("G", "B"):
            if ImageChops.difference(red, image.getchannel(channel)).getbbox():
                raise ValueError("Color present. Use --color rgb.")
        image = red
    if all(
        lo == hi for lo, hi in (image.getextrema() if color == "rgb" else [image.getextrema()])
    ):
        raise ValueError("Empty or uniform figure.")
    expected = pixel_digest(image)
    mode, size = image.mode, image.size
    target.parent.mkdir(exist_ok=True, parents=True)
    if work is not None:
        Path(work).mkdir(exist_ok=True, parents=True)
    tags = {305: "sports-sci / PDFium / Pillow"}
    if description:
        tags[270] = description
    with TemporaryDirectory(dir=work) as temp:
        path = Path(temp) / "verified.tif"
        image.save(path, "TIFF", dpi=(dpi, dpi), compression="tiff_lzw", tiffinfo=tags)
        image.close()
        with Image.open(path) as reread:
            t = reread.tag_v2
            if (
                reread.format != "TIFF"
                or reread.n_frames != 1
                or reread.size != size
                or reread.mode != mode
                or t.get(259) != 5
                or t.get(296) != 2
                or (float(t[282]), float(t[283])) != (dpi, dpi)
                or (description and t.get(270) != description)
                or pixel_digest(reread) != expected
            ):
                raise RuntimeError("TIFF pixel or metadata verification failed.")
        os.replace(path, target)
    return dict(
        figure=target.name,
        pixels=list(size),
        dpi=dpi,
        mode=mode,
        compression="LZW",
        mm=[round(n * 25.4 / dpi, 3) for n in size],
        pixels_match_render=True,
        pixel_sha256=expected,
        pdf_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        tiff_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("target", type=Path)
    p.add_argument("--dpi", type=int, default=600)
    p.add_argument("--width-mm", type=float, help="Default is the PDF page width.")
    p.add_argument("--color", choices=["rgb", "gray"], default="rgb")
    p.add_argument("--description", help="Optional ASCII attribution.")
    p.add_argument("--work", type=Path, help="Temporary working directory on the output volume.")
    try:
        print(json.dumps(export(**vars(p.parse_args()))))
    except (ValueError, RuntimeError, OSError) as error:
        p.error(str(error))
