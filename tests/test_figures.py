"""Integration and rejection tests. Only repository fixtures are used."""

import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from ink_guard import score
from plot_aggregates import digest, layout, load_spec, render, validate
from series_checks import centiles, composition, interval, paint_order, survival
from sports_palette import audit, journal
from sports_panels import PLOTS, tile_color


def example(name):
    return load_spec(ROOT / "examples" / f"{name}.json")


class Graphics(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name) / "work"
        self.out = Path(temp.name) / "results"

    def test_export_every_panel(self):
        seen = set()
        for path in sorted((ROOT / "examples").glob("*.json")):
            with self.subTest(path.name):
                spec = load_spec(path)
                self.assertEqual(spec["status"], "illustration")
                seen.update(p["kind"] for p in spec["panels"])
                report = render(spec, self.out, self.work)
                self.assertFalse(report["pdf"]["issues"])
                self.assertTrue(report["tiff"]["pixels_match_render"])
                self.assertGreater(report["svg"]["editable_text"], 0)
                self.assertEqual(report["svg"]["embedded_images"], 0)
                self.assertLess(report["svg"]["max_error_pt"], 0.003)
                if path.stem == "survival":
                    self.assertEqual(report["svg"]["risk_labels"], 14)
                self.assertEqual(json.loads((self.work / path.name).read_text("utf-8")), report)
                for folder, ext in [
                    ("PDF", "pdf"),
                    ("SVG", "svg"),
                    ("TIFF", "tif"),
                    ("preview", "png"),
                ]:
                    dest = self.out / folder / f"{path.stem}.{ext}"
                    self.assertEqual(digest(dest), report["sha256"][dest.name])
                    if ext == "svg":
                        self.assertIn("Illustrative data only", dest.read_text("utf-8"))
                    if ext == "tif":
                        with Image.open(dest) as image:
                            self.assertEqual(image.info["dpi"], (600, 600))
                            self.assertEqual(image.tag_v2[259], 5)
                            self.assertLess(
                                abs(image.width - 600 * spec["size_mm"][0] / 25.4), 1.01
                            )
        self.assertEqual(seen, set(PLOTS))

    def test_existing_edited_file(self):
        spec = example("paired")
        render(spec, self.out, self.work)
        svg = self.out / "SVG/paired.svg"
        svg.write_text("manually edited")
        with self.assertRaisesRegex(ValueError, "existing output changed"):
            render(spec, self.out, self.work)
        self.assertEqual(svg.read_text(), "manually edited")

    def test_source_status_guard(self):
        spec = example("paired")
        render(spec, self.out, self.work)
        with self.assertRaisesRegex(ValueError, "different data status"):
            render(spec | {"status": "approved_aggregate"}, self.out, self.work)

    def test_duplicate_and_nonfinite_json(self):
        path = self.out.with_suffix(".json")
        for bad in ('{"x":0,"x":1}', '{"x":NaN}', '{"x":Infinity}'):
            path.write_text(bad)
            with self.assertRaises(ValueError):
                load_spec(path)

    def test_unsafe_identifiers_and_directories(self):
        for name in ("../test", "NUL", "bad id", ""):
            with self.assertRaises(ValueError):
                validate(example("paired") | {"id": name})
        for work in (self.out, self.out / "nested", self.out.parent):
            with self.assertRaises(ValueError):
                render(example("paired"), self.out, work)

    def test_linked_matrix(self):
        for field in ("x", "y"):
            a = example("activity")
            a["panels"][1]["series"][0][field][0] += 0.01
            with self.assertRaisesRegex(ValueError, "matrix"):
                validate(a)

    def test_cropped_and_overlapping_panels(self):
        for x in (0, 30, 182):
            a = example("activity")
            a["panels"][1]["rect"][0] = x
            with self.assertRaises(ValueError):
                validate(a)

    def test_role_and_data_validation(self):
        for name, field, value in [
            ("paired", "groups", ["A", "B"]),
            ("survival", "risk", {}),
            ("distribution", "total", 500),
            ("centiles", "name", "X"),
        ]:
            a = example(name)
            a["panels"][0][field] = value
            with journal(), self.assertRaises((ValueError, KeyError)):
                layout(a)
        a = example("activity")
        a["roles"]["3 sessions"] = "blue"
        with journal(), self.assertRaisesRegex(ValueError, "visual encoding"):
            layout(a)

    def test_layout_checks(self):
        for key, val in [
            ("xlabel", "A" * 220),
            ("ylabel", "示例"),
            ("ylim", [0.8, 2]),
            ("zero_group", "separate"),
        ]:
            a = example("activity")
            a["panels"][1][key] = val
            with journal(), self.assertRaises(ValueError):
                layout(a)

    def test_interval_and_reference(self):
        opts = dict(
            x=[0, 1, 2],
            y=[0.9, 1, 1.1],
            lo=[0.7, 1, 0.9],
            hi=[1.1, 1, 1.3],
            name="95% CI",
            isolated_zero=True,
            reference=[1, 1],
        )
        self.assertEqual(interval(**opts).connected[0], (1, 2))
        for change in [
            dict(x=[0, 0, 1]),
            dict(name="error"),
            dict(lo=[1, 1, 1]),
            dict(hi=[1, 1.1, 1.3]),
            dict(lo=[0, 1, 0.9], log=True),
            dict(x=[1, 2, 3]),
        ]:
            with self.assertRaises(ValueError):
                interval(**(opts | change))

    def test_percentages(self):
        opts = dict(names=["a", "b"], values=[30, 70], denominators=["s", "s"], exclusive=True)
        self.assertEqual(composition(**opts), (0, 30, 100))
        for change in [
            dict(values=[30, 71]),
            dict(denominators=["x", "s"]),
            dict(exclusive=False),
            dict(composites={"all": [["a", "b"], 89]}),
        ]:
            with self.assertRaises(ValueError):
                composition(**(opts | change))

    def test_probability_bounds_and_risk(self):
        for y, n in [
            ([1, 90], [10, 9]),
            ([0.6, 0.7], [9, 8]),
            ([1, 0.9], [10, 11]),
            ([1, 0.9], [10, 8.5]),
        ]:
            with self.assertRaises(ValueError):
                survival([0, 1], y, n)

    def test_crossing_centiles(self):
        with self.assertRaises(ValueError):
            centiles({5: [1, 3], 95: [2, 2]}, levels=[5, 95])

    def test_colour_limits(self):
        audit()
        for mode, limits in [("ratio", [0.5, 3]), ("difference", [-1, 2])]:
            with self.assertRaises(ValueError):
                tile_color(0.75, mode, limits)

    def test_occlusion(self):
        before = Image.new("RGB", (80, 10), "white")
        ImageDraw.Draw(before).line((0, 4, 79, 4), fill="black")
        after = before.copy()
        ImageDraw.Draw(after).line((20, 4, 39, 4), fill="white")
        region = [dict(name="guide", box=[0, 0, 80, 10], color="#000000", parts=4, split="x")]
        self.assertTrue(score(before, before, region)["pass_all"])
        self.assertFalse(score(before, after, region)["pass_all"])
        layers = {"guide": 1, "line": 2, "band": 3}
        self.assertEqual(
            list(paint_order(layers, ["guide"], ["band"])), ["band", "line", "guide"]
        )
        with self.assertRaises(ValueError):
            paint_order(layers, ["unknown"])


if __name__ == "__main__":
    unittest.main()
