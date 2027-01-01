# 怎么把一张体育科研图画清楚

[图谱](gallery.md) · [输入字段](inputs.md) · [回到首页](../README.md)

## 同一批数字，要读者比什么

只关心两组相差多少，优先用[哑铃图](../examples/paired.json)。需要同时看水平和不确定性，用[分组柱图](../examples/targets.json)或点区间图。柱子表示量的大小，必须从零起。对比值、带有负值的变化量或只想显示接近的估计值，改选有明确参考线的图。不要靠截短柱子夸大差距。

两种活动指标的单位、年龄组、标准化口径相同，且需要读者跨图比较时，用同一组 `share_y`。程序核对刻度、标签和图高。模型、权重、分母是否真的可比，仍要由作图人查表。两幅图画的是心率和步数时，不应共用数轴。

## 对照 figures4papers 后的取舍

[Chen Liu 的制图技能](https://github.com/ChenLiu-1996/figures4papers/tree/daa2833f03878454cb9b6ad3f9ecb68acad36ade/scientific-figure-making)给出了多种图例、排版和图形编码建议。Sports SCI Figures 将其中适合汇总结果的做法写成可执行的输入约束与导出核查。

| 设计问题 | 参考做法 | 这里的实现 |
|---|---|---|
| 多个面板要横向比较 | [并排指标和图例区域](https://github.com/ChenLiu-1996/figures4papers/blob/daa2833f03878454cb9b6ad3f9ecb68acad36ade/figure_ImmunoStruct/plot_bars.py) | 用刊宽和毫米间距算等大面板。单独给图例留空间，绘完量一下实际外框。图例挡住数据就停止 |
| 柱图需要准确读数 | [柱上标注和纹理](https://github.com/ChenLiu-1996/figures4papers/blob/daa2833f03878454cb9b6ad3f9ecb68acad36ade/figure_CellSpliceNet/plot_ablation.py) | 柱顶是估计值。数字放在区间上限外，保留不对称上下界，反读 SVG 中的柱、区间线、两端横线和数值 |
| 有序组别的层次 | [同色分级](https://github.com/ChenLiu-1996/figures4papers/blob/daa2833f03878454cb9b6ad3f9ecb68acad36ade/figure_ImmunoStruct/plot_bars.py#L80) | 用类别顺序确定蓝、橙各自的明度。另加柱内渐变，核对 SVG 渐变方向、色值和引用 |
| 印刷丢失色彩 | [纹理与轮廓](https://github.com/ChenLiu-1996/figures4papers/blob/daa2833f03878454cb9b6ad3f9ecb68acad36ade/figure_ophthal_review/plot_trend.py) | 黑白印刷可切换至 `hatched`，图例同步。JSON 命令从导出 PDF 生成灰度校样。色标有方向的热图还要直接标数 |
| 点重叠后数量难读 | [透明点和重点标记](https://github.com/ChenLiu-1996/figures4papers/blob/daa2833f03878454cb9b6ad3f9ecb68acad36ade/figure_VIGIL/plot_concept.py) | 输入地区、队伍等汇总点。固定点形和透明度，空心圆能包住同坐标的方块。核查记录列出重叠数，不移动坐标 |
| 图稿缩小后难读 | [按用途调整图形和字体](https://github.com/ChenLiu-1996/figures4papers/blob/daa2833f03878454cb9b6ad3f9ecb68acad36ade/scientific-figure-making/references/design-theory.md) | 先按最终尺寸布图，从导出 PDF 回读字号和嵌字情况。保留可编辑 SVG 和 600 dpi TIFF |

## 蓝橙约定

蓝 `#17558F` 和橙 `#D6600A` 只代表预先选定的组别。不要按谁的结果更好或显著性换色。中性灰可给参照组，浅色带表达已注明类型的区间。连续热图的两端由色标定义，色标要标清单位和中点。遇到同页既有色标又有分组的情况，分开图例并在图注说明。

[分组柱图](inputs.md#bar-fill)沿用蓝橙分组。渐变采用单独调配的明暗色值。柱内颜色变化只用于视觉过渡，跨柱明暗只随类别次序变化。例图中 55 岁及以上组的蓝色最深，实际柱高最低。

## 验稿练习

1. 运行 [targets.json](../examples/targets.json)。看 `targets.gray.png`，核对 12 根柱的数值都在相应区间上方，两个面板的同一刻度等高。在副本里只改第二面板的上限，确认共享尺度检查会拒绝它。
2. 运行 [regions.json](../examples/regions.json)。输入有 36 个汇总点，坐标只有 35 个。横坐标 15、纵坐标 24 的圆和方块重叠。若同一组内多个点重合，相同点形依然可能互相遮挡。检查记录是判断点数的依据。
3. 跨栏缩至单栏时改 `size_mm` 并重新排版。空间不足时改成两行面板、减少标签或换图。仅把整幅图等比例缩小会同时缩小字号和线宽。

以上是图形和排版检查。它们不能判断结果的临床意义、调查设计是否合理或统计推断是否正确。
