#!/usr/bin/env python3
"""Copy the standalone skill into a new directory without touching existing skills."""

import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "sports-sci-figures"
FILES = [
    "LICENSE",
    "THIRD_PARTY_NOTICES.md",
    "requirements.txt",
    "README.md",
    "SKILL.md",
    "agents/openai.yaml",
    "docs/English.md",
    "docs/gallery.md",
    "docs/inputs.md",
    "docs/linked-panels.md",
    "docs/design.md",
]
SCRIPTS = [
    "bar_fills",
    "check_artwork",
    "export_tiff",
    "ink_guard",
    "install_skill",
    "linked_examples",
    "linked_layers",
    "linked_panels",
    "plot_aggregates",
    "series_checks",
    "sports_palette",
    "sports_panels",
]
EXAMPLES = [
    "activity",
    "centiles",
    "composition",
    "distribution",
    "paired",
    "survival",
    "targets",
    "regions",
    "changes",
    "ridges",
]


def install(parent):
    dest = Path(parent).expanduser() / NAME
    files = FILES + ["scripts/" + s + ".py" for s in SCRIPTS]
    for s in EXAMPLES:
        files.extend(["examples/" + s + ".json", "docs/figures/" + s + ".svg"])
    files.extend("docs/figures/" + key + ".svg" for key in ("profiles", "waves", "linked"))
    files.extend(["tests/test_figures.py", "tests/test_linked_layers.py", "tests/test_redraw.py"])
    for name in files:
        source = ROOT / name
        if (
            not source.is_file()
            or source.is_symlink()
            or not source.resolve().is_relative_to(ROOT)
        ):
            raise ValueError(f"Missing or unsafe package file {name}")
    dest.mkdir(parents=True, exist_ok=False)
    try:
        for name in files:
            (dest / name).parent.mkdir(exist_ok=True, parents=True)
            shutil.copy2(ROOT / name, dest / name)
    except Exception:
        shutil.rmtree(dest)
        raise
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--parent",
        type=Path,
        default=Path.home() / ".agents" / "skills",
        help="Parent skill directory. An existing skill will never be replaced.",
    )
    try:
        print(install(parser.parse_args().parent))
    except FileExistsError as exc:
        parser.error(f"Already exists, left unchanged: {exc.filename}")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
