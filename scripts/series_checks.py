"""Cross-figure checks for frozen estimates. Never fit, impute, reorder or repair data."""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass


def require(ok, message):
    if not ok:
        raise ValueError(message)


def numbers(values, name):
    if isinstance(values, (str, bytes)):
        raise ValueError(name + " must be a numeric sequence")
    try:
        values = tuple(values)
    except TypeError:
        raise ValueError(name + " must be a numeric sequence") from None
    if any(isinstance(x, bool) or type(x).__name__ in ("bool", "bool_") for x in values):
        raise ValueError(name + " contains a boolean")
    try:
        a = tuple(float(x) for x in values)
    except (TypeError, ValueError):
        raise ValueError(name + " must be numeric") from None
    require(
        bool(a) and all(map(math.isfinite, a)),
        name + " is empty or contains missing or non-finite values",
    )
    return a


def ordered(values, name="x"):
    a = numbers(values, name)
    require(
        all(left < right for left, right in zip(a, a[1:])),
        name + " must increase with no duplicate or missing positions",
    )
    return a


def label(text):
    import re

    if (
        not isinstance(text, str)
        or not text.strip()
        or re.search(
            r"[\u2e80-\u2fdf\u3400-\u9fff\uf900-\ufaff\ufffd\U00020000-\U000323af]", text
        )
    ):
        raise ValueError("Missing label, unsupported glyph or CJK in English artwork")
    return text.strip()


def grid(actual, expected, where="panels"):
    a, b = Counter(actual), Counter(expected)
    require(
        bool(b) and all(v == 1 for v in b.values()), where + " must have unique expected cells"
    )
    if a != b:
        raise ValueError(
            f"{where} missing {list((b - a).elements())[:3]}, extra {list((a - b).elements())[:3]}"
        )
    return len(b)


@dataclass(frozen=True)
class Band:
    x: tuple
    y: tuple
    lo: tuple
    hi: tuple
    name: str
    isolated_zero: bool = False

    @property
    def connected(self):
        i = int(self.isolated_zero)
        return self.x[i:], self.y[i:], self.lo[i:], self.hi[i:]


def interval(
    x, y, lo, hi, *, name, log=False, isolated_zero=False, reference=None, proportions=False
):
    """Use explicit endpoints. An SE is not a 95% CI. No automatic transformation."""
    import re

    name = label(name)
    require(
        re.fullmatch(
            r"(?:[Pp]ointwise |[Ss]imultaneous )?(?:(?:[1-9][0-9]?(?:\.[0-9]+)?)% (?:CI|CrI|PI)|IQR|SD|SEM|SE|Range|Min–max)",
            name,
        )
        is not None,
        "Specify the actual interval type",
    )
    x = ordered(x)
    y, lo, hi = (numbers(v, n) for v, n in [(y, "estimate"), (lo, "lower"), (hi, "upper")])
    require(len(x) == len(y) == len(lo) == len(hi), "interval lengths differ")
    if isolated_zero:
        require(
            x[0] == 0 and len(x) >= 3,
            "isolated zero needs zero and at least two positive positions",
        )
    for key, v, lower, upper in zip(x, y, lo, hi):
        require(lower <= v <= upper, f"interval excludes estimate at {key}")
        if log:
            require(lower > 0, f"nonpositive log endpoint at {key}")
        if proportions:
            require(0 <= lower <= upper <= 1, f"expected a proportion, not percent, at {key}")
    if reference is not None:
        key, null = reference
        require(key in x, "reference is not supplied")
        j = x.index(key)
        require(
            all(math.isclose(v[j], null, abs_tol=1e-8, rel_tol=0) for v in (y, lo, hi)),
            "reference is not fixed at its null",
        )
    return Band(x, y, lo, hi, name, isolated_zero)


def centiles(values, *, levels):
    ps = ordered(levels, "centile levels")
    require(0 <= ps[0] < ps[-1] <= 100, "use ordered centiles from 0 to 100")
    grid(list(values), ps, "centile levels")
    previous = None
    for key in ps:
        row = numbers(values[key], "centile")
        if previous is not None:
            require(len(row) == len(previous), "incomplete centile grid")
            require(all(b >= a for a, b in zip(previous, row)), f"crossing centiles at {key}")
        previous = row
    return len(previous) * len(ps)


def composition(
    names, values, *, denominators, exclusive, total=100, tolerance=1e-5, composites=None
):
    """The caller must confirm mutual exclusion from design, not just a sum of 100."""
    require(exclusive is True, "confirm exclusive categories before stacking")
    a = numbers(values, "parts")
    require(
        len(set(names)) == len(a) == len(names) == len(denominators),
        "mismatched categories or denominators",
    )
    require(
        len(set(denominators)) == 1
        and all(str(s).strip() and s is not None for s in denominators),
        "different target populations",
    )
    require(
        total in (1, 100) and 0 <= tolerance <= total * 0.001,
        "unexpected scale or rounding allowance",
    )
    require(all(0 <= v <= total for v in a), "component outside range")
    require(abs(math.fsum(a) - total) <= tolerance, "components do not sum to the declared total")
    v = dict(zip(names, a))
    for outcome, (parts, expected) in (composites or {}).items():
        require(
            outcome not in v
            and bool(parts)
            and set(parts) <= set(v)
            and len(set(parts)) == len(parts),
            "a composite was counted twice or has unknown members",
        )
        require(
            abs(math.fsum(v[i] for i in parts) - expected) <= tolerance,
            "aggregate differs from its components",
        )
    return tuple(math.fsum(a[:j]) for j in range(len(a) + 1))


def survival(times, s, at_risk=None):
    t = ordered(times, "survival times")
    vals = numbers(s, "survival")
    require(t[0] >= 0 and len(t) == len(vals), "unmatched or negative times")
    require(
        all(0 <= x <= 1 for x in vals) and all(a >= b for a, b in zip(vals, vals[1:])),
        "survival must be non-increasing on [0,1]",
    )
    if at_risk is not None:
        n = numbers(at_risk, "at risk")
        require(
            len(n) == len(t) and all(x >= 0 and x.is_integer() for x in n),
            "risk table needs integer counts aligned with these times",
        )
        require(
            all(a >= b for a, b in zip(n, n[1:])),
            "risk table increases, check delayed entry before using a closed-cohort template",
        )
    return len(t)


def same_mapping(records):
    by_name = {}
    for key, style in records:
        require(
            by_name.setdefault(key, style) == style,
            "one series changed encoding across panels: " + str(key),
        )
    return by_name


def paint_order(layers, foreground, behind=()):
    """Keep visible guides and labels above ribbons, with explicit, stable order."""
    tail = list(foreground)
    bottom = list(behind)
    grid(bottom + tail, bottom + tail, "explicit layer order")
    require(all(k in layers for k in bottom + tail), "missing requested layer")
    return {k: layers[k] for k in bottom + [k for k in layers if k not in bottom + tail] + tail}
