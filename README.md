# Sports SCI Figures

**把核对过的体育科研汇总结果画成英文图。** 输入数值，Python 负责画图、排版和核对导出文件。可以直接运行，也可以作为 Codex 技能使用。

[English](docs/English.md) · [示例图谱](docs/gallery.md) · [输入字段](docs/inputs.md) · [八个绘图函数](docs/linked-panels.md) · [技能说明](SKILL.md) · [MIT](LICENSE)

## 改一行数据，图会怎样变？

两幅图中，橙色始终代表 B 队。前测都是每周 3 小时。把 B 队的后测从 2.5 改成 5.5 小时，变化量就从 **−0.5 变成 +2.5**。柱子从零线下方移到上方，长度变成原来的 5 倍，排名从最后升到第一。其他 5 支队的数据、纵轴和配色都保持不变。

![两组模拟输入的变化量柱图。橙色 B 队由最右侧的负值移到最左侧的正值。](docs/figures/changes.svg)

[两组输入](examples/changes.json) · [画柱和排序的代码](scripts/linked_layers.py) · [导出后的坐标测试](tests/test_redraw.py) · [可编辑 SVG](docs/figures/changes.svg)

每行给出队名、前测、后测和表中报告的变化量。程序先核对 `post − pre = change`，再按变化量排序。并列时保留输入顺序。试着只改后测、漏改变化量，程序会在导出前指出错误。

## 山峦森林图怎么画？

横线表示区间，橙色方块表示合并估计，短竖线标记各研究的估计值，蓝色轮廓按行缩放。四层分别读取。第三行没有提供分布和研究点，因此只画合并估计与区间。

![六项运动表现的模拟山峦森林图，包含研究数、各研究点位、效应轮廓及合并估计和区间。](docs/figures/ridges.svg)

[模拟输入](examples/ridges.json) · [表格和图层代码](scripts/linked_panels.py) · [可编辑 SVG](docs/figures/ridges.svg)

可以自己验证。复制 `ridges.json`，把第一行 Jump height 的 `estimate` 从 `0.32` 改成 `0.12`。图中数轴宽 86 mm，跨度为 2。重画后方块会向左移动 **8.6 mm**，右侧数字更新。区间线和山峰轮廓都留在原处。[测试](tests/test_redraw.py)会从最终 SVG 读回这些位置。这一步仅用模拟数据检验绘图逻辑。

## 从哪里开始

| 手里有什么 | 推荐入口 | 会得到什么 |
|---|---|---|
| R、Stata、Python 或其他软件已经算好的汇总表 | 复制 [10 份 JSON 示例](examples/)中最接近的一份，使用 [plot_aggregates.py](scripts/plot_aggregates.py) | 11 种面板，可组合排版。输出 PDF、SVG、600 dpi TIFF、PNG、灰度校样和核查记录 |
| 已有 Matplotlib 脚本，想加入边际分布、波形差值、桑基与气泡等 | [8 个可导入的函数](docs/linked-panels.md)和 [3 套可运行组图](scripts/linked_examples.py) | 按自己的版面组合图层。示例命令输出 PDF 和 SVG |
| 想让助手按研究问题选图 | 安装 [Agent Skill](SKILL.md)，提供汇总表和单位、参照组、区间说明 | 先核对输入，再出图并复查 |

山峦森林图和配对变化柱图同时提供 JSON 与 Python 两种入口。所有示例均使用模拟值。脚本只在本地绘图，无需上传参与者记录，也不会拟合模型或补算缺失区间。

## 先跑通一张图

使用 Python 3.11–3.13。也可以直接[下载 ZIP](https://github.com/532025497/sports-sci-figures/archive/refs/heads/main.zip)，解压后在含 `SKILL.md` 的目录打开终端，跳过前两行。

**macOS / Linux**

~~~bash
git clone https://github.com/532025497/sports-sci-figures.git
cd sports-sci-figures
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/plot_aggregates.py examples/changes.json --output build/figures --work build/checks
~~~

**Windows PowerShell**

~~~powershell
git clone https://github.com/532025497/sports-sci-figures.git
Set-Location sports-sci-figures
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/plot_aggregates.py examples/changes.json --output build/figures --work build/checks
~~~

首次运行可能需要建立字体缓存。Windows 使用 Python 3.12 时把 `-3.13` 改为 `-3.12`。下文的 `python` 均指安装上述依赖的解释器，在 PowerShell 中可写成 `.\.venv\Scripts\python.exe`。

| 文件 | 用途 |
|---|---|
| `build/figures/preview/changes.png` | 快速看排版 |
| `build/figures/PDF/changes.pdf` | 按实际刊宽核对字形和矢量线条 |
| `build/figures/SVG/changes.svg` | 在矢量编辑器中选中文字、渐变和数据标记 |
| `build/figures/TIFF/changes.tif` | 600 dpi RGB，LZW 无损压缩 |
| `build/checks/changes.gray.png` | 灰度校样，检查线型、符号和明暗 |
| `build/checks/changes.json` | 来源、字号、坐标误差、印刷像素和文件校验值 |

运行下面的命令可生成山峦森林图、三套组图样例，并单独复查改数据后的图形。组图样例目录须为新路径。

~~~bash
python scripts/plot_aggregates.py examples/ridges.json --output build/figures --work build/checks
python scripts/linked_examples.py build/linked
python -m unittest discover -s tests -p "test_redraw.py" -v
~~~

## 公共数据库论文常用图

这张模拟图把活动量和力量训练频次放进同一张热图。右侧曲线取自左侧的两行，另带各点已给出的 95% 置信区间。导出前逐列核对两边的数值。

![模拟的活动量和训练频次联合暴露热图，右侧为对应两行的曲线和区间。](docs/figures/activity.svg)

[联合暴露参数](examples/activity.json) · [蓝橙渐变分组柱图](docs/figures/targets.svg) · [地区汇总散点](docs/figures/regions.svg) · [带风险人数的生存曲线](docs/figures/survival.svg) · [更多示例](docs/gallery.md)

~~~bash
python scripts/plot_aggregates.py examples/activity.json --output build/figures --work build/checks
python scripts/plot_aggregates.py examples/targets.json --output build/figures --work build/checks
python scripts/plot_aggregates.py examples/regions.json --output build/figures --work build/checks
~~~

年龄组等有顺序的分组柱图可设 `"bar_fill": "ordered"`，柱顶浅、柱底深，同组随年龄档逐级加深。地区等无序类别用默认的 `gradient`。[五种填色方式](docs/inputs.md#bar-fill)说明了什么时候适合改用平涂或纹理。

## 换成自己的数据

1. 在[图谱](docs/gallery.md)选版式。复制对应的 JSON 或示例函数到项目工作区。保留原始汇总表。
2. 替换来源、单位、参照组、数值和上下限。`illustration` 会在成图标出演示用途。只有已核对并获准使用的研究汇总才用 `approved_aggregate`。从图片估读的坐标用 `digitized`，同时交代误差和来源。详见[输入字段](docs/inputs.md)。
3. 把成品和检查记录分开放在同一磁盘的两个目录。逐项核对最终刊宽下的图例、分母、小数位和区间。手动改过的同名文件会阻止覆盖，此时选择新路径。

### 作为 Codex 技能使用

从仓库根目录运行以下命令。默认复制到 `~/.agents/skills/sports-sci-figures`。已有同名目录时会停止。安装程序只复制技能文件，Python 依赖使用前面准备好的环境。

~~~bash
python scripts/install_skill.py
~~~

新开会话后可以这样提问。

> 用 `$sports-sci-figures` 读取这份汇总表。先核对单位、分母、参照组和区间，再用蓝橙配色画英文图。保留可复用输入，给我矢量 PDF、可编辑 SVG 和 600 dpi TIFF。没有分布曲线的行只画估计和区间。

## 核查与限制

JSON 命令会检查预设的输入约束、画布边界、部分文字冲突、SVG 坐标与标签、PDF 字体和位图，以及重新读取的 TIFF 像素。还可[检查局部参考线](docs/inputs.md#局部验线)。这些检查可以发现转录和排版问题。研究结论、统计模型、原表和期刊要求仍需作者核对。SVG 换设备可能替换字体，核对字形请使用 PDF。

~~~bash
python -m unittest discover -s tests -v
~~~

欢迎用最小模拟输入提交 [Issue](https://github.com/532025497/sports-sci-figures/issues)，附上 Python 版本、命令和预期结果。请勿附个人信息、未公开稿件和受限图件。

## 来源和许可

本项目从体育科研工作流的绘图实践中整理而来。文献图复刻练习帮助我们识别图层遮挡、缩印和跨面板转录问题。这里只收录独立编写的代码、方法与模拟示例。

分组柱、独立图例和印刷校样的设计参考了 [Chen Liu 的 figures4papers](https://github.com/ChenLiu-1996/figures4papers)。[设计对照](docs/design.md)记录取舍。制图思路也参考了 [FL-Bin 的 sportsci-workflow](https://github.com/FL-Bin/sportsci-workflow/tree/257484f22c927b26ac33e44699f4a5c973a3c33e/skills/sportsci-figures)。两者可独立使用，详见[来源与依赖](THIRD_PARTY_NOTICES.md)。本仓库采用 [MIT License](LICENSE)。
