# 六个模拟示例，七类统计图

[返回首页](../README.md) · [数据格式](inputs.md) · [English](English.md)

每张图下面的文件都是对应输入。在首页命令里替换 JSON 文件名即可重画。所有数值仅为演示。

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
