# Sports SCI Figures

[中文首页](../README.md) · [Gallery](gallery.md) · [MIT](../LICENSE)

Turn verified summary statistics into editable English figures. Nine panel types cover grouped bars with optional intervals, aggregate scatter plots, exposure curves with explicit bounds, heatmaps, centile bands, closed-cohort survival plots with numbers at risk, 100% stacks, paired dot plots and equal-width histograms.

![A synthetic exercise exposure heatmap and two matching curves with confidence bands](figures/activity.svg)

The renderer checks the two curves against selected rows of the matrix. All examples use synthetic data and carry a visible notice. No model fitting, participant files, cloud service or API key is required.

## Run locally

Use Python 3.11–3.13. Clone the repository or download the [ZIP](https://github.com/532025497/sports-sci-figures/archive/refs/heads/main.zip) and open the extracted directory. In a virtual environment, run the following from the repository root.

~~~bash
python -m pip install -r requirements.txt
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
