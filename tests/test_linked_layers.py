"""Independent checks for the optional aggregate panel API."""

import math
import re
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from matplotlib.figure import Figure

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from linked_examples import render
from linked_layers import (
    area_radius,
    bubble_rows,
    draw_bubble_trend,
    draw_changes,
    draw_ecdf,
    draw_flow_bubbles,
    draw_marginal,
    draw_ridges,
    draw_signed_matrix,
    draw_wave_pair,
    flow_layout,
    matrix_order,
    ordered_changes,
    wave_grid,
)

LEFT = ("Walk", "Jog", "Sprint")
RIGHT = ("Volume", "Intensity")
EDGES = (
    ("Walk", "Volume", 3),
    ("Jog", "Volume", 1),
    ("Jog", "Intensity", 2),
    ("Sprint", "Intensity", 3),
)
ROWS = (("Intensity", 0.4, 0.6, 5), ("Volume", 0.5, 0.3, 4))
CONTROL = [(0, 0.3, 0.2, 0.4), (1, 0.8, 0.7, 0.9)]
INTERVENTION = [(0, 0.4, 0.22, 0.6), (1, 0.7, 0.55, 0.85)]
DELTA = [(0, 0.1, -0.15, 0.35), (1, -0.1, -0.3, 0.1)]


class LinkedLayers(unittest.TestCase):
    def setUp(self):
        self.fig = Figure(figsize=(7, 5))

    def tearDown(self):
        self.fig.clear()

    def test_flow_for_shuffled_edges(self):
        args = ((1, 40), (3, 39))
        a = flow_layout(LEFT, RIGHT, EDGES, *args)
        b = flow_layout(LEFT, RIGHT, reversed(EDGES), *args)
        self.assertEqual(a, b)
        self.assertEqual(a["total"], 9)
        self.assertEqual(a["counts"], {"Volume": 4, "Intensity": 5})
        for side, pos in (("left", 0), ("right", 1)):
            for key, (x, y) in a[side].items():
                self.assertAlmostEqual(
                    y - x, sum(p[4] for p in a["paths"] if p[pos] == key)
                )
        self.assertEqual([r[0] for r in bubble_rows(a, ROWS)], list(RIGHT))

    def test_bad_flow(self):
        args = ((0, 32), (0, 32))
        for bad in [
            EDGES[:2],
            EDGES + (EDGES[0],),
            EDGES + (("Walk", "Other", 1),),
            EDGES + (("Walk", "Intensity", 0),),
            EDGES + (("Walk", "Intensity", float("inf")),),
        ]:
            with self.assertRaises(ValueError):
                flow_layout(LEFT, RIGHT, bad, *args)
        layout = flow_layout(LEFT, RIGHT, EDGES, *args)
        for bad in [ROWS[:1], ROWS + ROWS[:1], (ROWS[0], ("Volume", 1, 0.2, -2))]:
            with self.assertRaises(ValueError):
                bubble_rows(layout, bad)
        with self.assertRaises(ValueError):
            flow_layout(LEFT, RIGHT, EDGES, *args, gap=17)

    def test_physical_row_alignment_and_size(self):
        ax = self.fig.subplots(1, 2)
        spec = {
            "x_label": "Score",
            "area_label": "Count",
            "color_label": "Rate",
            "color_range": (0, 1),
            "area_is_count": True,
        }
        with self.assertRaisesRegex(ValueError, "totals"):
            draw_flow_bubbles(
                ax, LEFT, RIGHT, EDGES, [ROWS[0], ("Volume", 0.5, 0.3, 6)], **spec
            )
        result = draw_flow_bubbles(ax, LEFT, RIGHT, EDGES, ROWS, **spec)
        for point, key in zip(result["points"].get_offsets(), RIGHT):
            expected = sum(result["layout"]["right"][key]) / 2
            self.assertAlmostEqual(
                ax[0].transData.transform((1, expected))[1],
                ax[1].transData.transform(point)[1],
            )
        areas = result["points"].get_sizes()
        self.assertAlmostEqual(areas[0] / areas[1], 4 / 5)
        self.assertAlmostEqual(area_radius(4, math.pi) / area_radius(1, math.pi), 2)
        with self.assertRaises(ValueError):
            area_radius(0, 1)

    def test_marginal_coordinates(self):
        axes = self.fig.subplots(1, 2, sharey=True)
        groups = {"A": ("blue", [(1, 1), (1, 1), (2, 1)], [(0, 0), (1, 2), (2, 0)])}
        draw_marginal(axes, groups, y_limits=(0, 2), x_label="Week", y_label="Measure")
        self.assertEqual(len(axes[0].collections[0].get_offsets()), 3)
        self.assertEqual(axes[0].get_ylim(), axes[1].get_ylim())
        self.assertAlmostEqual(
            axes[0].transData.transform((1, 1))[1],
            axes[1].transData.transform((2, 1))[1],
        )
        with self.assertRaises(ValueError):
            draw_marginal(
                axes, groups, y_limits=(0, 1), x_label="Week", y_label="Measure"
            )
        with self.assertRaises(ValueError):
            draw_marginal(
                axes,
                dict(groups, B=groups["A"]),
                y_limits=(0, 2),
                x_label="Week",
                y_label="Measure",
            )

    def test_separate_uncertainty_and_sign(self):
        ax = self.fig.subplots(2, 1, sharex=True)
        result = draw_wave_pair(
            ax,
            CONTROL,
            INTERVENTION,
            DELTA,
            interval_type="SE",
            x_label="Time",
            y_label="Force",
        )
        self.assertEqual(result[-1], DELTA)
        self.assertEqual(ax[1].get_xlim(), ax[0].get_xlim())
        self.assertIn(0.35, ax[1].collections[0].get_paths()[0].vertices[:, 1])
        for bad in [
            DELTA[:1],
            [(0, -0.1, -0.3, 0.1), DELTA[1]],
            [(0, 0.1, 0.2, 0.3), DELTA[1]],
            [(0, 0.1, -0.3, 0.3), (1.1, -0.1, -0.3, 0.1)],
            list(reversed(DELTA)),
        ]:
            with self.assertRaises(ValueError):
                wave_grid(CONTROL, INTERVENTION, bad, interval_type="SE")
        for kind, level in [("SE", 95), ("CI", None), ("SD or SE", None), ("CI", 100)]:
            with self.assertRaises(ValueError):
                draw_wave_pair(
                    ax,
                    CONTROL,
                    INTERVENTION,
                    DELTA,
                    interval_type=kind,
                    level=level,
                    x_label="Time",
                    y_label="Force",
                )

    def test_geometry_mismatch(self):
        a, b = self.fig.subplots(1, 2)
        with self.assertRaisesRegex(ValueError, "physical"):
            draw_wave_pair(
                (a, b),
                CONTROL,
                INTERVENTION,
                DELTA,
                interval_type="SE",
                x_label="Time",
                y_label="Force",
            )
        with self.assertRaises(ValueError):
            draw_wave_pair(
                (a, a),
                CONTROL,
                INTERVENTION,
                DELTA,
                interval_type="SE",
                x_label="Time",
                y_label="Force",
            )

    def test_matrix_reordering_and_missing(self):
        lab = ["A", "B", "C"]
        order = ["C", "A", "B"]
        m = [[1, 0, None], [0, 1, -0.07], [None, -0.07, 1]]
        a = self.fig.subplots()
        res = draw_signed_matrix(a, lab, m, order, limit=1)
        self.assertEqual(res["cells"], [[1, None, -0.07], [None, 1, 0], [-0.07, 0, 1]])
        self.assertEqual([x.get_text() for x in a.get_xticklabels()], order)
        self.assertEqual([x.get_text() for x in a.get_yticklabels()], order)
        self.assertEqual(sum(x.get_text() == "NA" for x in a.texts), 2)
        self.assertEqual(sum(x.get_text() == "0" for x in a.texts), 2)
        for bad in ("ABC", ["B", "B", "C"], ["A", "B", "Other"]):
            with self.assertRaises(ValueError):
                matrix_order(lab, m, bad)
        for bad in [
            {"limit": 0.99},
            {"limit": 1, "digits": 0},
            {"limit": 1, "relation": "antisymmetric"},
        ]:
            with self.assertRaises(ValueError):
                draw_signed_matrix(a, lab, m, order, **bad)

    def test_matrix_sign(self):
        names = ["A", "B"]
        m = [[None, 0.7], [-0.7, None]]
        self.assertEqual(
            matrix_order(names, m, names[::-1], relation="antisymmetric")[0][1], -0.7
        )
        with self.assertRaises(ValueError):
            matrix_order(names, m, names)
        with self.assertRaises(ValueError):
            matrix_order(names, [[1, None], [0, 1]], names)

    def test_missing_ridge_does_not_get_shape(self):
        rows = [
            ("Jump", 0.2, 0.01, 0.39, [(-0.1, 0), (0.2, 1), (0.4, 0)], [0.1]),
            ("Sprint", 0, -0.3, 0.3, None, []),
        ]
        a = self.fig.subplots()
        opts = {
            "x_limits": (-1, 1),
            "interval_type": "CrI",
            "level": 90,
            "x_label": "Effect",
        }
        res = draw_ridges(a, rows, **opts)
        self.assertEqual(res["rows"][1][4], [])
        self.assertIn("90% CrI", res["handles"][0].get_label())
        self.assertEqual(len(a.collections), 3)
        for bad in [
            [(-0.1, 0), (0.2, -1), (0.4, 0)],
            [(0.1, 1), (0.1, 2)],
            [(0, 0), (1, 0)],
        ]:
            with self.assertRaises(ValueError):
                draw_ridges(a, [("Jump", 0.2, 0, 0.4, bad, [])], **opts)

    def test_changes_are_stable_and_signed(self):
        rows = [("A", 0.7, 0.5, -0.2), ("B", 0.4, 0.7, 0.3), ("C", 0.5, 0.8, 0.3)]
        orig, disp = ordered_changes(rows)
        self.assertEqual(orig, rows)
        self.assertEqual([q[0] for q in disp], ["B", "C", "A"])
        for bad in [
            rows + rows[:1],
            [("A", 0, 1, -1)],
            [("B", 0, float("nan"), 0.2)],
            [],
        ]:
            with self.assertRaises(ValueError):
                ordered_changes(bad)
        ax = self.fig.subplots()
        draw_changes(ax, rows, y_label="Change", prefix="team")
        self.assertEqual(ax.patches[-1].get_y(), -0.2)
        self.assertEqual(ax.patches[-1].get_height(), 0.2)
        with self.assertRaises(ValueError):
            draw_changes(ax, rows, y_label="Change", prefix="../../../")

    def test_change_panels_keep_distinct_gradients_and_zero(self):
        a, b = self.fig.subplots(1, 2)
        rows = [("A", 1, 2, 1), ("B", 2, 1, -1)]
        draw_changes(a, rows, y_label="Change", prefix="set1")
        with self.assertRaisesRegex(ValueError, "prefix"):
            draw_changes(b, rows, y_label="Change", prefix="set1")
        self.assertEqual(len(b.patches), 0)
        b.set_yscale("log")
        with self.assertRaisesRegex(ValueError, "linear"):
            draw_changes(b, rows, y_label="Change", prefix="set2")
        self.assertEqual(len(b.patches), 0)
        b.set_yscale("linear")
        draw_changes(b, rows, y_label="Change", prefix="set2")
        self.assertEqual(len(b.patches), 2)

    def test_bubbles_encode_area(self):
        a = self.fig.subplots()
        spec = {
            "x_label": "Week",
            "y_label": "Difference",
            "band_label": "95% CI",
            "weight_label": "Weight",
        }
        result = draw_bubble_trend(
            a, [(1, 2, 1), (1, 2, 4)], [(1, 0, -1, 1), (2, 0.3, -0.6, 0.9)], **spec
        )
        sizes = result["points"].get_sizes()
        self.assertAlmostEqual(sizes[1] / sizes[0], 4)
        with self.assertRaises(ValueError):
            draw_bubble_trend(
                a, [(1, 2, 0)], [(1, 0, -1, 1), (2, 0.3, -0.6, 0.9)], **spec
            )
        with self.assertRaises(ValueError):
            draw_bubble_trend(
                a, [(1, 2, 1)], [(1, 0, -1, 1), (2, 0.3, -0.6, 0.1)], **spec
            )

    def test_cdf_domain(self):
        ax = self.fig.subplots()
        good = {"A": ("blue", [(1, 0.2), (2, 1)]), "B": ("orange", [(2, 0.6), (3, 1)])}
        draw_ecdf(ax, good, x_label="Score")
        for step in ax.lines[::2]:
            self.assertEqual(step.get_drawstyle(), "steps-post")
            self.assertEqual([step.get_xdata()[0], step.get_xdata()[-1]], [1, 3])
            np.testing.assert_allclose(step.get_ydata()[[0, -1]], [0, 1])
        for bad in [
            [(2, 0.6), (2, 1)],
            [(2, 0.6), (3, 0.9)],
            [(0, 0.5), (1, 0.4), (2, 1)],
        ]:
            with self.assertRaises(ValueError):
                draw_ecdf(ax, {"A": ("blue", bad)}, x_label="Score")

    def test_three_original_synthetic_examples_export_as_vectors(self):
        with TemporaryDirectory() as tmp:
            render(tmp)
            for key in ("profiles", "waves", "linked"):
                doc = ET.parse(Path(tmp, key + ".svg"))
                self.assertEqual(len(doc.findall(".//{*}image")), 0)
                self.assertGreater(len(doc.findall(".//{*}text")), 8)
                text = " ".join(el.text or "" for el in doc.findall(".//{*}text"))
                self.assertIn("Synthetic aggregate examples", text)
                if key == "profiles":
                    self.assertEqual(len(doc.findall(".//{*}linearGradient")), 3)
                pdf = Path(tmp, key + ".pdf").read_bytes()
                self.assertNotRegex(pdf, rb"/Subtype\s*/Image\b")
                self.assertIn(b"/FontFile2", pdf)
                self.assertIsNone(re.search(rb"/Subtype\s*/Type3\b", pdf))


if __name__ == "__main__":
    unittest.main()
