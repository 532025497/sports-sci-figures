# Sports SCI Figures

[中文首页](../README.md) · [Gallery](gallery.md) · [MIT](../LICENSE)

Turn verified summary statistics into editable English figures. Seven panel types cover exposure curves with explicit bounds, heatmaps, centile bands, closed-cohort survival plots with numbers at risk, 100% stacks, paired dot plots and equal-width histograms.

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

## Use with an agent

Run `python scripts/install_skill.py` to install the files under `~/.agents/skills/sports-sci-figures`, or supply `--parent` to choose a different skills directory. This **does not install Python packages**. Start a new session and give the agent the path to the Python interpreter where you installed the dependencies.

> Use `$sports-sci-figures` to plot the supplied summary table. Verify units, intervals and denominators. Use blue and orange consistently and export the figure, input JSON and verification report.

## Bring your own table

Copy the closest [example](../examples) into your project. Set `id` to a portable filename stem, `source` to a precise table and model locator, and `size_mm` to the print dimensions. Panel `rect` uses millimetres from the bottom left, in the order left, bottom, width, height. Match group names exactly in `roles` and panel data. Replace all example values and labels.

Use `approved_aggregate` only for authorized, verified results. Use `published_table` for published numbers, `digitized` for coordinates read from a plot and `illustration` for synthetic examples. The last three add a visible note. Supply actual bounds and the precise interval type. Never label an SE as a confidence interval.

Check the final render against the original results and caption. Export checks cannot verify the study design, initial transcription, source permission, scientific claims or journal acceptance. For the methods and boundaries see [SKILL.md](../SKILL.md) and [provenance](../THIRD_PARTY_NOTICES.md).
