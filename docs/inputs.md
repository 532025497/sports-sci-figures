# 从汇总表到图

[首页](../README.md) · [图谱](gallery.md) · [English](English.md)

## JSON 怎么填

先复制最接近的[示例](../examples)。输入是一个 UTF-8 JSON 对象，重复的键和非有限常量会被拒绝。保留一份独立的原表用于最终复核。

| 字段 | 含义 |
|---|---|
| `id` | 文件名主体，用英文字母开头，后续为字母、数字、短横线或下划线。避免 Windows 保留名 |
| `source` | 可以定位的结果表、行列和模型名。写入检查记录，避免使用姓名、账号或绝对路径 |
| `status` | 见下方来源表，按真实情况填写 |
| `size_mm` | 版面宽、高，单位 mm。控制印刷字号和 TIFF 像素 |
| `roles` | 组名到 `blue`、`orange`、`neutral` 或 `secondary` 的映射，按含义指定，全图保持不变 |
| `panels` | 面板列表。每项含唯一 `id` 和 `kind`。手工排版时另填 `rect`，使用 `panel_grid` 时省略。矩形格式为左、下、宽、高，从纸面左下角起算，单位 mm。只量坐标区域，给图例、轴名和脚注单独留白 |
| `font`、`font_size`、`min_pt` | 可选。默认 DejaVu Sans、9 pt、最小 7.4 pt。根据目标期刊修改。导出前检查字体是否可用 |
| `legend`、`notes` | 图例的 `x`、`y` 为相对整页的位置，`columns` 为列数。注释数组的每项用 `at` 给出毫米坐标，用 `text` 给出英文内容 |

| 来源状态 | 要求 |
|---|---|
| `illustration` | 模拟示例。图内显示 Illustrative data only |
| `digitized` | 从图中量取。标注来源及近似误差，不能据此恢复个体数据 |
| `published_table` | 已发表汇总表。记录文章和表号，另核再使用权限 |
| `approved_aggregate` | 已核查且获准使用的本研究结果。该标记由使用者确认，程序不会判断授权或真实性 |

前三类自动加图内说明，`credit` 可加英文短句。不要通过更改状态隐藏来源。不同来源、独立样本和不同模型分别存放。

## 版面与印刷

[分组柱示例](../examples/targets.json) 以 180 × 99 mm 为画布，位置和间距均为毫米。以下内容放在顶层。

~~~json
{
  "panel_grid": {"columns": 2, "rect": [17, 22, 158, 51], "gap_mm": [23, 0]},
  "legend": {"rect": [8, 85, 164, 12], "columns": 2}
}
~~~

- `panel_grid.rect` 是所有坐标区域的外框。`gap_mm` 依次是列间距、行间距。按输入顺序从左上向右排，排满换行。上例每个坐标区宽 (158 − 23) / 2 = 67.5 mm。空白要能放下刻度、轴名和标题。单独指定每幅图的位置时删除 `panel_grid`。
- `legend.rect` 在数据区外预留空间。不能与旧写法 `legend.x` 或 `legend.y` 混用。图例太宽时调整 `columns` 或留白。每次绘图都会检查图例的实际位置，旧配置中压住坐标区的图例也会被拒绝。报告的 `layout` 记录面板和实际图例外框。
- 每个需共用纵轴尺度的面板填写相同的 `share_y` 字符串，例如 `"rate"`。程序核对范围、刻度、单位标签、参考线、线性或对数尺度以及物理高度。分组柱还核对组序、类别序和填色方式。它不会自动改动数据或量程。
- 查看检查目录中的 `<id>.gray.png`。这是从最终 PDF 渲染出的灰度预览，保留彩色原稿。若在编辑器里修改过 PDF，校样也要重新核对。自动导出不会覆盖手工改过的校样。

## 十一种面板

数值轴使用 `xlim`、`ylim`、`xticks`、`yticks`、`xlabel` 和 `ylabel`。对数轴设 `xlog` 或 `ylog`，上下限都必须为正。比值的无效线 `null` 通常为 1，差值为 0。不要通过换刻度文字改变单位。

| 组件 | 最少需要什么 | 特别核对 |
|---|---|---|
| [ridge_forest](../examples/ridges.json) | `rows`、`xlabel`、`xlim`、`xticks`、`null`、`interval_type`、`level` | 按原顺序排结局。逐行提供名称、研究数、估计、上下限和可选的分布轮廓与研究点。保留独立的数值列 |
| [signed_change](../examples/changes.json) | `rows`、`aggregate_only: true`、`xlabel`、`ylabel`、`ylim`、`yticks` | 每支队都提供前测、后测、报告的变化量。逐行核对差值后按降序绘图，保留明确的零点 |
| [grouped_bar](../examples/targets.json) | `categories`、`xlabel`、`ylabel`、`ylim`、`yticks`，每个 `series` 提供 `name` 和 `y`。有区间时全部给出 `lo`、`hi` 和 `interval` | 线性纵轴必须从 0 开始并标 0。`percent: true` 时按 0–100 检查。保留柱顶留白，`digits` 控制直标精度。默认显示估计值（`direct`），[填色](#bar-fill)默认用 `gradient` |
| [scatter](../examples/regions.json) | 填写数值轴、`aggregate_only: true`、汇总单位 `unit` 及每组 `name`、`x`、`y` | `alpha` 范围 0.25–1，`marker_pt` 基准尺寸 2–10。只接受汇总点，不计算拟合、点权重或随机位移。检查记录中 `coincident` 等于总点数减去唯一坐标数 |
| [curve](../examples/activity.json) | `series` 内每组有 `name`、递增的 `x` 和对应的 `y`。画带时给 `lo`、`hi`、`interval` | `95% CI`、`SE`、`IQR` 代表不同含义。上下限逐点提供。`reference` 只用于区间也固定在无效值的点 |
| [matrix](../examples/activity.json) | `rows`、`columns`、`values`、`digits`、`scale`、`range`、`key` 和 `keyname` | 缺测填 `null`，显示 NA。`ratio` 两端乘积为 1，`difference` 两端关于 0 对称。单向量可用 `blue` 或 `orange` |
| [centile](../examples/centiles.json) | `x`、五个升序的 `levels` 和对应的五行 `values` | 以中位数为中心，内外两对百分位互补。每列不能交叉 |
| [survival](../examples/survival.json) | `series` 传入随时间非增的 0–1 生存概率。可选 `risk` 使用同名组，逐列对齐 `xticks` | 阶梯为右连续。闭合队列风险人数应为非增整数。延迟入组、竞争风险或删失符号需另做适配 |
| [composition](../examples/composition.json) | `categories`、`group_names` 和 `groups`。每个 `parts` 成分提供 `value` 与 `denominator`。确认 `exclusive` 为真，`total` 为 1 或 100 | 同一条柱须使用一致的人群、权重和模型。合计可放 `composites` 做核对，不能再堆叠一次。舍入容差 `tolerance` 须有依据 |
| [paired](../examples/paired.json) | 两个 `groups`、行名 `labels` 和按组名索引的 `values`，另给横轴配置 | 行顺序一致，连线只表示这两个值的差距。小空间可用 `direct: false` 关闭数值直标 |
| [histogram](../examples/distribution.json) | 等宽箱边界 `edges`、频数 `counts`、合计 `total` 及组名 `name` | 边界比箱数多一个。可加 `observed` 和 `obs_name`。不等宽分箱需要另行处理密度 |

### 山峦森林图

复制 [ridges.json](../examples/ridges.json)。每行的 `name` 唯一，`k` 是研究数，`estimate`、`lo`、`hi` 属于同一个估计，必须在同一线性量轴内。面板级 `interval_type` 取 `CI` 或 `CrI`，`level` 使用百分数，例如 95。把参照值 `null` 列入横轴刻度。

- `profile` 是按横坐标严格递增的 `[x, height]` 列表。高度非负，按行最高点归一化。缺少分布时写 `null`。程序不会从区间推造分布。
- `marks` 是研究点的横坐标，数量不能超过 `k`，未提供时用 `[]`。重合点保持原位。若只显示部分点位，请用图注说明。
- 数值区之外左留至少 41 mm，右留至少 43 mm 放表格，示例使用 45 和 49 mm。用实际刊宽检查长结局名和区间。`digits` 控制数值列显示精度。保留足够的小数位以区分近零值和区间端点。
- 颜色固定表示图层，`roles` 可以是空对象。方块、区间和密度各自读取。换数据时逐行复核方向、单位和研究数。

### 配对变化柱图

复制 [changes.json](../examples/changes.json)。每个汇总单位的 `name`、`pre`、`post` 和 `change` 一起存放。程序检查 `post − pre = change`，绝对差容许 1e-8 的浮点误差。若表中值经过舍入，回到原始精度核对。并列时保持原输入顺序。别用参与者记录替代队伍汇总。

`highlight` 可填一个已存在的名称。该行无论排第几都用橙色，其他行用蓝色。`thresholds` 可列出至多三条 `[英文图例, 数值]` 参考线，实际用途和来源应在图注中说明。必须保留 0 刻度，量程还要容下柱外数字。比较同一批队伍时可用 `share_y` 固定尺度和高亮对象。

### 同一数据画两次

在曲线序列里写 `"matrix_row": {"panel": "A", "row": "0"}`。程序要求该行的列名可转成数值且与曲线横坐标逐项相等，行值也必须与纵坐标相等。若两份表显示精度不同，回到同一份未舍入的汇总表。不允许通过放宽比较掩盖两者差异。

### 单独建模的零组

面板填 `"zero_group": "separate"`，每条序列填 `"isolated_zero": true`。第一项必须是零，后续至少两个正剂量点，提供全部上下限和区间类型。只在线性横坐标下使用。图中零组显示为独立的点和区间。

<a id="bar-fill"></a>
## 分组柱的填色方式

在每个 `grouped_bar` 面板里填写 `bar_fill`。同一图例下各面板的模式要一致。按顺序变色时，先核对 `categories` 和数据列一一对应，面板间的类别和次序也要相同。

| 取值 | 视觉效果 | 适用情况 |
|---|---|---|
| `gradient`（默认） | 柱底深、柱顶浅，同组各柱一致 | 地区或运动项目等无序分类 |
| `ordered` | 柱内柔和渐变，同组逐列加深 | 年龄组、随访时间等有序分类 |
| `steps` | 每根柱子用单色，同组逐列加深 | 希望保留层次且每根柱子平涂 |
| `solid` | 固定纯色和轮廓 | 期刊要求使用纯色 |
| `hatched` | 蓝色实心，橙色斜纹 | 双色难以分辨或黑白印刷 |

旧文件的 `hatch: true` 对应 `hatched`，`hatch: false` 对应 `solid`。改用渐变时请移除 `hatch`，同一面板同时指定两个字段会报错。SVG 使用可编辑的线性渐变，PDF 使用矢量着色。投稿前请检查最终宽度的彩色和灰度校样。

## 局部验线

全图的空白区域可能使局部缺线不易察觉。对同版式、同配色、同尺寸的两张 PNG，可用 `ink_guard.py` 检查指定区域。例子假设一条蓝色横线位于第 100 行附近。按实际图像修改坐标和颜色，保存为 `regions.json`。

~~~json
[{"name":"guide","box":[10,96,210,105],"color":"#17558F","split":"x","parts":5,"radius":2,"recall":0.8}]
~~~

~~~bash
python scripts/ink_guard.py reference.png candidate.png regions.json
python scripts/check_artwork.py build/figures/PDF/activity.pdf --min-pt 7.4
~~~

像素框从左上角量起，右边和下边不包含在框内。`parts` 按指定方向分段，检查目标颜色的覆盖和误涂。换色重排的图不适用。成图命令不会自动猜测参照框或调用验线程序。

## 如果运行失败

- **文字重叠或裁切**　先增加版面留白、调整 `rect` 或减少图例列数。保留读得清的字号，不静默缩短组名。
- **区间超框**　核对单位、参照和上下限，确认无误后扩展量程。不要把越界端点直接截断。
- **同名输出已改动**　命令会比较已有文件和核查记录。手工改动、记录缺失或状态变化时，请选一对新的成品和检查目录。通过校验的同名自动成图会被更新。
- **依赖找不到**　使用同一 Python 解释器安装依赖、运行绘图和测试。SVG 保留文字，其他电脑若缺字可能替换字体。
