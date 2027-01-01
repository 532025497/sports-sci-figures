"""Check geometry in the finished SVG after changing the synthetic inputs."""

import re
import sys
import unittest
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from plot_aggregates import layout, load_spec, read_svg
from sports_palette import journal


def example(key):
    return load_spec(ROOT / "examples" / f"{key}.json")


def svg(spec):
    with journal(size=spec["font_size"]):
        fig, checks, _ = layout(spec)
        with BytesIO() as buf:
            fig.savefig(buf, format="svg")
            raw = buf.getvalue()
        fig.clear()
    read_svg(BytesIO(raw), checks)
    return ET.fromstring(raw), checks


def find(doc, gid):
    part = doc.find(f'.//*[@id="{gid}"]')
    if part is None:
        raise AssertionError(gid)
    return part


def vertices(part):
    path = part.find(".//{*}path")
    return [
        float(t) for t in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?", path.get("d"))
    ]


def text(node):
    return "".join(node.itertext()).strip()


def stops(node):
    return [s.get("stop-color") for s in node.findall(".//{*}stop")]


class DataRedraw(unittest.TestCase):
    def test_move_one_estimate_and_keep_ci_and_profile(self):
        spec = example("ridges")
        original, _ = svg(spec)
        # Artificial input change to test rendering only. No model is fitted.
        spec["panels"][0]["rows"][0]["estimate"] = 0.12
        updated, _ = svg(spec)
        before, after = [
            float(find(tree, "g1_r0_estimate").find(".//{*}use").get("x"))
            for tree in [original, updated]
        ]
        # Convert page points to mm. A change of -0.20 on [-1, 1] spans -8.60 mm.
        self.assertAlmostEqual((after - before) * 25.4 / 72, -8.6, places=5)
        self.assertEqual(text(find(updated, "g1_r0_estimate_label")), "0.12 (0.08, 0.56)")
        for tag in ["g1_r0_interval", "g1_r0_outline", "g1_r0_fill", "g1_r1_outline"]:
            self.assertEqual(vertices(find(original, tag)), vertices(find(updated, tag)))
        self.assertIsNone(updated.find('.//*[@id="g1_r2_outline"]'))
        self.assertIsNone(updated.find('.//*[@id="g1_r2_fill"]'))
        self.assertEqual(text(find(updated, "g1_r2_outcome")), "Sprint speed")
        self.assertIn("0.09", text(find(updated, "g1_r2_estimate_label")))
        self.assertEqual(len(find(updated, "g1_r0_ticks").findall(".//{*}use")), 7)
        header = next(e for e in updated.findall(".//{*}text") if e.text == "Effect profile")
        top = min(vertices(find(updated, "g1_ref"))[1::2])
        self.assertLess(float(header.get("y")), top)

    def test_profile_can_change_without_changing_estimate(self):
        spec = example("ridges")
        original, _ = svg(spec)
        spec["panels"][0]["rows"][0]["profile"][4][1] = 0.8
        updated, _ = svg(spec)
        self.assertNotEqual(
            vertices(find(original, "g1_r0_outline")), vertices(find(updated, "g1_r0_outline"))
        )
        for tree in (original, updated):
            self.assertNotIn("image", {e.tag.rsplit("}", 1)[-1] for e in tree.iter()})
        for tag in ("g1_r0_estimate", "g1_r0_ticks"):
            before, after = [
                [(m.get("x"), m.get("y")) for m in find(tree, tag).findall(".//{*}use")]
                for tree in (original, updated)
            ]
            self.assertEqual(before, after)

    def test_change_sign_rank_and_height_at_constant_colour(self):
        spec = example("changes")
        tree, _ = svg(spec)
        a, b = "g1_change_delta_5", "g2_change_delta_0"
        for key, number in [(a, "−0.5"), (b, "+2.5")]:
            self.assertEqual(text(find(tree, key + "_key")), "B")
            self.assertEqual(text(find(tree, key + "_label")), number)
            self.assertEqual(
                [s.lower() for s in stops(find(tree, key))], ["#ffa64c", "#edc68f"]
            )
        lo, hi = (vertices(find(tree, k))[1::2] for k in (a, b))
        self.assertAlmostEqual(min(lo), max(hi), places=5)
        ratio = (max(hi) - min(hi)) / (max(lo) - min(lo))
        self.assertAlmostEqual(ratio, 5.0, places=5)
        # Equalise the two tables. Heights and the order of keys must then agree.
        spec["panels"][1]["rows"] = spec["panels"][0]["rows"]
        same, _ = svg(spec)
        for j in range(6):
            left, right = (f"g{i}_change_delta_{j}" for i in [1, 2])
            self.assertEqual(text(find(same, left + "_key")), text(find(same, right + "_key")))
            self.assertEqual(
                vertices(find(same, left))[1::2], vertices(find(same, right))[1::2]
            )
        self.assertEqual(text(find(same, "g2_change_delta_5_key")), "B")

    def test_rejects_inconsistent_inputs(self):
        for key, field, replacement in [
            ("changes", "highlight", "Q"),
            ("changes", "aggregate_only", False),
            ("changes", "ylim", [-1, 2.51]),
            ("changes", "thresholds", [["Too high", 5]]),
            ("changes", "ylog", True),
            ("ridges", "rect", [20, 24, 86, 78]),
            ("ridges", "level", 0.95),
            ("ridges", "null", 0.1),
            ("ridges", "digits", 0),
            ("ridges", "legend", False),
        ]:
            spec = example(key)
            for p in spec["panels"]:
                p[field] = replacement
            if key == "changes" and field == "ylim":
                # Explicit headroom example, with a label above a valid endpoint.
                for p in spec["panels"]:
                    p["yticks"] = [-1, 0, 1, 2]
            with self.subTest(field=field), self.assertRaises(ValueError):
                svg(spec)
        for key, field, value in [
            ("changes", "post", 7),
            ("ridges", "k", 3),
            ("ridges", "estimate", 0.87),
            ("ridges", "lo", -1.1),
        ]:
            spec = example(key)
            spec["panels"][0]["rows"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                svg(spec)

    def test_rejects_altered_export(self):
        for key, gid, target, attr, new in [
            ("ridges", "g1_r0_k", "text", None, "9"),
            ("ridges", "g1_r0_outcome", "text", None, "Wrong row"),
            ("ridges", "g1_r0_estimate", "use", "x", "5"),
            ("ridges", "g1_r0_outline", "path", "d", "M 0 0 L 2 1"),
            ("changes", "g2_change_delta_0_key", "text", None, "C"),
            ("changes", "g2_change_delta_0_label", "text", None, "+0.5"),
            ("changes", "g2_change_delta_0", "stop", "stop-color", "#FF0000"),
        ]:
            tree, checks = svg(example(key))
            el = find(tree, gid).find(".//{*}" + target)
            if attr:
                el.set(attr, new)
            else:
                el.text = new
            with self.subTest(gid=gid), self.assertRaises(ValueError):
                read_svg(BytesIO(ET.tostring(tree)), checks)

    def test_guide_does_not_overprint_value_label(self):
        spec = example("changes")
        for p in spec["panels"]:
            p["thresholds"] = [["Guide", 1.1]]
        with journal(size=spec["font_size"]):
            fig, _, _ = layout(spec)
            for ax in fig.axes:
                guide = next(a for a in ax.lines if a.get_label() == "Guide")
                label = next(a for a in ax.texts if a.get_text() == "+0.8")
                self.assertGreater(label.get_zorder(), guide.get_zorder())
                self.assertEqual(label.get_bbox_patch().get_facecolor(), (1, 1, 1, 1))
            fig.clear()


if __name__ == "__main__":
    unittest.main()
