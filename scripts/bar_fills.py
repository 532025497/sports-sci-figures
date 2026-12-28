"""Blue–orange group fills. The category order, never the estimate, sets the shade."""

import numpy as np
from matplotlib.colors import to_hex, to_rgb, to_rgba
from matplotlib.legend_handler import HandlerBase
from matplotlib.patches import Rectangle
from matplotlib.transforms import IdentityTransform
from series_checks import require
from sports_palette import COLORS

# Each pair is (base, crown), from the first to the last ordered category.
RAMPS = {
    "blue": (("#588AB9", "#97BFDE"), ("#244F80", "#558DBB")),
    "orange": (("#EEAA75", "#FADBB4"), ("#D56730", "#F3A36A")),
    "neutral": (("#8495A7", "#BCCAD6"), ("#41546A", "#8597AA")),
    "secondary": (("#5498BE", "#9DD6E6"), ("#18668E", "#5BAEC1")),
}


def bar_mode(panel):
    """Respect older JSON files with an explicit hatch switch."""
    if "hatch" in panel:
        require(
            type(panel["hatch"]) is bool and "bar_fill" not in panel,
            "use either legacy hatch or bar_fill",
        )
        return "hatched" if panel["hatch"] else "solid"
    mode = panel.get("bar_fill", "gradient")
    require(mode in ("gradient", "ordered", "steps", "solid", "hatched"), "unknown bar_fill")
    return mode


def mix(a, b, t):
    return to_hex((1 - t) * np.array(to_rgb(a)) + t * np.array(to_rgb(b)))


def bar_colors(role, mode, count):
    if mode in ("solid", "hatched"):
        return [(COLORS[role].line,) * 2] * count
    light, dark = RAMPS[role]
    fills = []
    for i in range(count):
        t = i / (count - 1) if mode != "gradient" and count > 1 else 0.56
        base, crown = (mix(a, b, t) for a, b in zip(light, dark))
        if mode == "steps":
            base = crown = mix(base, crown, 0.46)
        fills.append((base, crown))
    return fills


class GradientBar(Rectangle):
    """Use native SVG paint servers and vector triangles in PDF. No image layer."""

    def __init__(self, xy, width, height, *, stops, **kwargs):
        self.stops = stops
        super().__init__(xy, width, height, facecolor=stops[0], edgecolor="none", **kwargs)

    def draw(self, renderer):
        if not self.get_visible():
            return
        if self.get_height() == 0 or self.stops[0] == self.stops[1]:
            return super().draw(renderer)
        x0, y0, x1, y1 = self.get_window_extent(renderer).extents
        base, crown = self.stops
        tag = self.get_gid()
        renderer.open_group("patch", gid=tag)
        if hasattr(renderer, "writer") and hasattr(renderer.writer, "element"):
            # SVG y increases downward. Keep each bar a single editable path.
            h = renderer.get_canvas_width_height()[1]
            y0, y1 = h - y0, h - y1
            w = renderer.writer
            w.start("defs")
            w.start("linearGradient", id=tag + "_paint", x1="0%", y1="100%", x2="0%", y2="0%")
            w.element("stop", offset="0%", **{"stop-color": base})
            w.element("stop", offset="100%", **{"stop-color": crown})
            w.end("linearGradient")
            w.end("defs")
            d = f"M {x0:.6f} {y0:.6f} L {x1:.6f} {y0:.6f} L {x1:.6f} {y1:.6f} L {x0:.6f} {y1:.6f} Z"
            w.element("path", d=d, fill=f"url(#{tag}_paint)")
        else:
            pts = np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]])
            rgba = np.array([to_rgba(base), to_rgba(base), to_rgba(crown), to_rgba(crown)])
            indices = [[0, 1, 2], [0, 2, 3]]
            gc = renderer.new_gc()
            try:
                self._set_gc_clip(gc)
                renderer.draw_gouraud_triangles(
                    gc, pts[indices], rgba[indices], IdentityTransform()
                )
            finally:
                gc.restore()
        renderer.close_group("patch")
        self.stale = False


class BarKey:
    def __init__(self, name, tag, colors):
        self.name = name
        self.tag = tag
        self.colors = colors

    def get_label(self):
        return self.name


class BarKeyHandler(HandlerBase):
    """One key for a common fill, or a compact strip of ordered swatches."""

    def create_artists(
        self, legend, orig_handle, xdescent, ydescent, width, height, fontsize, trans
    ):
        colors = orig_handle.colors
        n = min(4, len(colors)) if colors[0] != colors[-1] else 1
        step = width / n
        return [
            GradientBar(
                (step * i - xdescent, -ydescent),
                step - (0.5 if n > 1 else 0),
                height,
                transform=trans,
                stops=colors[round(j)],
                gid=f"{orig_handle.tag}_key{i}",
            )
            for i, j in enumerate(np.linspace(0, len(colors) - 1, n))
        ]
