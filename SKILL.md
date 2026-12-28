---
name: sports-sci-figures
description: "Create English sports and exercise science figures from verified aggregate results. Use for 体育科研绘图, 公共调查数据可视化, 蓝橙配色, 渐变柱状图, 分组柱图, 地区散点图, 灰度校样, grouped bars, aggregate scatter, dose curves, heatmaps, centile bands, survival curves with risk tables, 100% stacked bars, paired dot plots, histograms, editable SVG, vector PDF or 600 dpi TIFF. Supports plotting and artwork checks only."
---

# Sports SCI Figures

Use the user's language for discussion. Keep chart labels in English. This skill runs on aggregate values using local Python. Do not access participant records, fit models, impute, or infer missing intervals.

## Establish the source

1. Identify the study design, population, units, time scale, weights, reference group, estimate and interval type. Check each against the supplied results. Identify the exact source table, row and model without writing personal identifiers to the config.
2. Keep estimates, endpoints and denominators as supplied. Ask for missing inputs only if they block the requested figure. Do not reconstruct points from AUC, extrapolate a curve, or pass example values off as study results.
3. Choose a [working example](docs/gallery.md) and read the [field guide](docs/inputs.md). Copy the JSON to the project work area and replace its contents. Only use `approved_aggregate` for verified and authorized study summaries. Keep `published_table`, `digitized` and `illustration` outputs in separate directories with the automatic label intact.

## Design and draw

Consult the [design comparison](docs/design.md) when choosing a display for multi-panel comparisons, publication width or grayscale printing.

- For nonnegative categorical levels, use [grouped bars](examples/targets.json) with a zero baseline, direct values above supplied endpoints and a fixed blue/orange group order. Default to soft vertical gradients. Use `bar_fill: ordered` for ordered categories such as age bands, keeping the same shades in every panel. Never shade by significance or sort by bar height. For monochrome print use `hatched`. For small differences between two groups prefer paired dots. Do not truncate bars, fabricate errors or treat percentages from different denominators as interchangeable.
- Use [scatter](examples/regions.json) only for explicitly identified aggregate units such as regions or teams. Preserve coincident points, disclose the reported count and do not infer individual-level associations from regional summaries.
- Use `panel_grid` for equal panels with physical spacing. Reserve `legend.rect` outside plotting areas. Use `share_y` only for the same units and comparable estimates. When crowded, wrap panels to another row or edit the margins before reducing type size.

- Compare two groups with stable blue and orange roles, distinct markers and line styles. Use a grey reference and keep the same meaning across panels. Only use a diverging scale when there is a real midpoint.
- Match the panel to the available information. Keep zero separate if modelled separately. Use the same denominators within each stack. Never show survival for a cross-sectional comparison. Keep centile ranges distinct from uncertainty bands.
- Preserve the requested physical dimensions, group order and English units. Only change layout to fix collisions. Stop and report any conflict about source values or scale. For unsupported designs, explain the limitation before considering another chart.
- Resolve scripts relative to this file. Run in the project's working directory. Use an interpreter with [the dependencies](requirements.txt) installed. Keep both destination directories outside the skill and on the same volume. Replace angle-bracket placeholders with actual paths.

~~~bash
python "<skill-dir>/scripts/plot_aggregates.py" "<work>/figure.json" --output "<project>/figures" --work "<work>/checks"
~~~

## Read back and deliver

1. Require a successful exit and read the JSON report. Compare estimates, labels, units, denominators, reference lines and intervals to the source independently of the export checks.
2. View the PNG preview under the output directory and the `<id>.gray.png` proof under the checks directory. At intended print width check readability, clipping, colour meaning, grey-scale cues, risk-table alignment and whether bands hide guides. To compare matched renders, use the optional [regional checks](docs/inputs.md#局部验线).
3. Provide the PDF, SVG, TIFF, preview, grayscale proof, reusable config and check report, keeping work files separate from deliverables. State unresolved data or layout limitations. Never claim acceptance, statistical validity or permission to reproduce a source image based on export checks.
