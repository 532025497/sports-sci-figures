# Sports SCI Figures

[中文首页](../README.md) · [Gallery](gallery.md) · [MIT](../LICENSE)

Turn verified sports science summaries into editable English figures. The JSON renderer handles eleven panel types, including ridge forest plots, ranked changes, grouped bars, aggregate scatter plots, exposure curves, heatmaps, centile bands, survival plots with risk tables, 100% stacks, paired dot plots and equal-width histograms.

## What changes when the numbers change?

![Two simulated sets of team averages, plotted on identical axes with team B in orange](figures/changes.svg)

In [changes.json](../examples/changes.json) team B starts at 3 hours/week in both tables. Its follow-up changes from 2.5 to 5.5. The displayed change moves from −0.5 to +2.5, shifting the orange bar from last to first. The other five teams keep their values. Each row requires `name`, `pre`, `post` and `change`. The renderer checks that the change equals post minus pre, keeps the original order for ties and tracks a highlighted team by name.

![Six synthetic estimates with separate interval, profile and study layers](figures/ridges.svg)

Each row in [ridges.json](../examples/ridges.json) has a unique outcome, study count, estimate, interval, profile and study marks. Set `profile` to `null` and `marks` to `[]` when unavailable. Set `interval_type` to `CI` or `CrI` and `level` in percent, such as 95. The profiles are scaled by their own maxima. Leave 41 mm to the left and 43 mm to the right of the numeric plot for the table.

Try changing the first estimate from 0.32 to 0.12. On the 86 mm axis from −1 to 1 the square moves 8.6 mm to the left. The printed value updates. The interval and profile stay fixed. The [redraw tests](../tests/test_redraw.py) check this by reading the exported SVG.

## Survey figures

![A synthetic exercise exposure heatmap and two matching curves with confidence bands](figures/activity.svg)

The renderer checks the two curves against selected rows of the matrix. All examples use synthetic data and carry a visible notice. No model fitting, participant files, cloud service or API key is required.

## Run locally

Use Python 3.11–3.13. Clone the repository or download the [ZIP](https://github.com/532025497/sports-sci-figures/archive/refs/heads/main.zip) and open the extracted directory. In a virtual environment, run the following from the repository root.

~~~bash
python -m pip install -r requirements.txt
python scripts/plot_aggregates.py examples/changes.json --output build/figures --work build/checks
python scripts/plot_aggregates.py examples/ridges.json --output build/figures --work build/checks
python scripts/plot_aggregates.py examples/activity.json --output build/figures --work build/checks
python -m unittest discover -s tests -v
~~~

Open `build/figures/preview/activity.png`. The other folders contain a vector PDF, live-text SVG and lossless RGB TIFF at 600 dpi. The separate verification report is `build/checks/activity.json`. Keep the two directories separate on the same volume. An edited file or different source status prevents replacement. Use new directories to keep edits.

## Comparing groups in print

[Grouped bars](../examples/targets.json) use a zero origin, category order checks, explicit lower and upper bounds, and soft vertical gradients. Set `bar_fill` to `ordered` for progressive shades across age groups or `steps` for flat swatches in the same sequence. For unordered categories use the default `gradient`. The `solid` and `hatched` modes preserve the original print options. Legacy `hatch` and `bar_fill` are mutually exclusive. [Aggregate scatter](../examples/regions.json) keeps the original coordinates. The report counts coincident values, including the two groups at (15, 24). The examples are synthetic.

Use `panel_grid` to specify the enclosing rectangle and horizontal and vertical gaps in millimetres. Number panels from the top left across rows. Assign a common `share_y` identifier only when panels should have the same scale and height. Set `legend.rect` to reserve an area outside the axes. Inspect the PDF-derived `<id>.gray.png` in the checks directory. See the [design comparison](design.md) for the rationale.

~~~bash
python scripts/plot_aggregates.py examples/targets.json --output build/figures --work build/checks
python scripts/plot_aggregates.py examples/regions.json --output build/figures --work build/checks
~~~

## Use with an agent

Run `python scripts/install_skill.py` to install the files under `~/.agents/skills/sports-sci-figures`, or supply `--parent` to choose a different skills directory. This **does not install Python packages**. Start a new session and give the agent the path to the Python interpreter where you installed the dependencies.

> Use `$sports-sci-figures` to plot the supplied summary table. Verify units, intervals and denominators. Use blue and orange consistently and export the figure, input JSON and verification report.

## Bring your own table

Copy the closest [example](../examples) into your project. Set `id` to a portable filename stem, `source` to a precise table and model locator, and `size_mm` to the print dimensions. Panel `rect` uses millimetres from the bottom left, in the order left, bottom, width, height. Match group names exactly in `roles` and panel data. Replace all example values and labels.

Use `approved_aggregate` only for authorized, verified results. Use `published_table` for published numbers, `digitized` for coordinates read from a plot and `illustration` for synthetic examples. The last three add a visible note. Supply actual bounds and the precise interval type. Never label an SE as a confidence interval.

Check the final render against the original results and caption. Export checks cannot verify the study design, initial transcription, source permission, scientific claims or journal acceptance. For the methods and boundaries see [SKILL.md](../SKILL.md) and [provenance](../THIRD_PARTY_NOTICES.md).

## Linked panels in Python

See the [eight components](linked-panels.md) and the [runnable examples](../scripts/linked_examples.py). Run `python scripts/linked_examples.py build/linked` with a new destination directory from the skill root to produce three synthetic PDF and SVG proofs. The Python functions accept precomputed aggregates and preserve supplied row keys, scales, weights and interval types. Use separate inputs for the two conditions and their contrast. Profiles may be absent. Keep the missing shape absent. Use `vector_colorbar` on a reserved axis and verify the rendered keys and values. The JSON command supports `ridge_forest` and `signed_change` alongside the nine earlier types. The other six linked components use the Python API. [View the three plates](gallery.md#python).
