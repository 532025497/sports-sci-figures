# 体育科研绘图示例

[返回首页](../README.md) · [数据格式](inputs.md) · [English](English.md)

前两张展示山峦森林图和按变化量排序的柱图。十份 JSON 涵盖十一种面板，在首页命令里替换输入文件名即可重画。另有[三张 Python 组图](#python)展示八个函数的用法。所有输入均为模拟数据。

## 山峦森林图 · Ridge forest

![Six exercise outcomes with independent estimates, intervals, study marks and row-scaled profiles](figures/ridges.svg)

[ridges.json](../examples/ridges.json) 每行保留研究数、合并估计和区间。仅在有独立输入时叠加蓝色分布轮廓与短竖线。某行缺少轮廓时保持空白。轮廓峰高各自缩放，不能跨行比较绝对高度。

## 配对变化 · Signed change

![The same orange team moves from last to first after its input is changed](figures/changes.svg)

[changes.json](../examples/changes.json) 只改 B 队的后测和对应变化量。两幅图使用相同刻度、参考线和橙色标识。标签和高亮跟着队名移动。[验证脚本](../tests/test_redraw.py)从 SVG 读回标签、渐变和柱长。

## 分组柱和不对称区间 · Grouped bars

![Two panels with matching percentage axes and different fill patterns](figures/targets.svg)

[targets.json](../examples/targets.json) 用固定的组别次序比较两项运动指标。蓝橙两组随年龄段逐级加深，柱顶颜色较浅，便于辨认区间端点。两组共用图例，纵轴从零开始。

## 地区汇总散点 · Aggregate scatter

![Blue rings and orange squares with a separate legend](figures/regions.svg)

[regions.json](../examples/regions.json) 每个点代表一组地区汇总值。坐标 (15, 24) 上的空心圆和实心方块在同一个位置，不给数据加随机偏移。[查看核对方法](design.md)。

## 联合暴露与区间曲线 · Heatmap and curves

![Activity heatmap and curves](figures/activity.svg)

[activity.json](../examples/activity.json) 同一行的比值在两个面板中复用。参考线位于置信带上方。这里只连接给定的估计点，曲线不代表新拟合的模型。

## 百分位带 · Centiles

![Centiles by age](figures/centiles.svg)

[centiles.json](../examples/centiles.json) 从外到内依次读 P5–P95、P25–P75 和中位数。带宽描述分布范围，不能解释成估计精度。

## 生存曲线与风险表 · Survival

![Two step curves and an aligned number-at-risk table](figures/survival.svg)

[survival.json](../examples/survival.json) 每个时点下方都能读到两组风险人数。只适用于提供了实际阶梯坐标的闭合队列，缺少事件时间时不要把几个摘要点连接成完整生存曲线。

## 构成比例 · Composition

![Stacked percentages of active time](figures/composition.svg)

[composition.json](../examples/composition.json) 每条横柱代表一次训练，各强度的分钟数共用该次训练的活动总分钟数作分母。各成分必须互斥。

## 配对点图 · Paired dots

![Weekday and weekend activity minutes](figures/paired.svg)

[paired.json](../examples/paired.json) 把同一项目的两个均值放在同一行。游泳一行特意给出相等的数，方块和空心圆同心显示，不移动数据位置。

## 频数与观测值 · Histogram

![Frequency histogram with an observed value](figures/distribution.svg)

[distribution.json](../examples/distribution.json) 蓝柱给出等宽分箱频数，橙线标记观测值。输入是分箱结果，程序不根据图形反推检验概率。

<a id="python"></a>
## 三张 Python 组图

在仓库根目录运行 `python scripts/linked_examples.py build/linked`，使用新的目标目录。每张图输出 PDF 和保留文字的 SVG。要复用自己的汇总数据，请参考[函数输入说明](linked-panels.md)和[完整代码](../scripts/linked_examples.py)。

### 分布、配对变化和趋势

![Marginal distributions, cumulative steps, signed changes and a weighted bubble plot](figures/profiles.svg)

`performance()` 将散点和边际轮廓对齐，另画经验分布、变化量排序和面积正比于权重的气泡。拟合线、区间和边际轮廓需单独给出。

### 两个条件、差值和结局分布

![Two condition waves and their independently supplied difference band, followed by ridge profiles](figures/waves.svg)

`waves()` 分别读入两种条件和差值的中心线与误差带。差值方向为干预组减对照组。下方分布图演示了只有合并结果时的处理。

### 流量、气泡和矩阵

![Flows aligned to terminal bubbles and a signed matrix with explicit missing cells](figures/linked.svg)

`linkage()` 用相同的终点名称对齐左侧流带和右侧气泡。矩阵按给定顺序同时重排行和列。灰色 NA 表示缺失。
