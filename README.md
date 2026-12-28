# Sports SCI Figures

**把已经核对过的体育科研结果，画成可以继续编辑的英文图。**

[English guide](docs/English.md) · [示例图谱](docs/gallery.md) · [数据格式](docs/inputs.md) · [与 figures4papers 的对照](docs/design.md) · [Agent Skill](SKILL.md) · [MIT](LICENSE)

用一张图同时回答两个问题。左边看活动量和力量训练频次的全部组合，右边抽出其中两行，展示估计值和 95% 置信区间。两边引用同一组数，导出前会核对每一列。

![模拟示例。左侧是不同运动量与力量训练频次的比值热图，右侧是每周零次及三次力量训练的曲线与置信区间。](docs/figures/activity.svg)

[查看这张图的输入](examples/activity.json) · [打开矢量图](docs/figures/activity.svg)

图中数据均为模拟值，仅演示画法。热图颜色表示比值相对 1 的高低，曲线的颜色和点形区分训练频次。

## 适合什么时候用

手上已有 R、Stata、Python 或其他软件输出的汇总表，想把它排成主图或补图，尤其是运动健康调查、队列研究、训练监测和体适能评价。可以直接运行 Python，也可以让支持 Agent Skills 的助手把汇总表整理成绘图参数。

- **9 类图**。分组柱图、汇总散点图、曲线与区间带、热图、百分位带、生存曲线与风险表、100% 堆积条、哑铃图和直方图。
- **蓝橙双重编码**。主组用蓝色空心圆和实线，对照组用橙色方块和虚线。缩印成灰度后仍有点形和线型可看。
- **四种成图**。矢量 PDF、保留文字的 SVG、600 dpi 无损 TIFF 和 PNG 预览。检查目录另存灰度校样和 JSON 核查记录。
- **只读汇总结果**。不拟合模型、不补缺失值、不猜区间，不需要上传受试者记录。命令行绘图在本地完成。

## 同一张图，两个指标怎么比

![模拟调查结果。左右两图采用同一百分比纵轴。蓝橙两组柱子随年龄段逐级加深，数字位于区间线外。](docs/figures/targets.svg)

[分组柱图参数](examples/targets.json) · [汇总散点图](docs/figures/regions.svg) · [为什么这样画](docs/design.md)

两个面板使用相同的纵轴和年龄顺序，柱子从零起画。蓝色表示女性，橙色表示男性。每根柱子从下到上逐渐变浅，年龄越大，同组的颜色越深。读数看柱高和数字，区间线使用输入表给出的两个端点。

示例在两个面板中都设了 `"bar_fill": "ordered"`。换成地区、项目等没有自然顺序的类别时，使用默认的 `gradient`，让同组各柱保持一致。[查看五种填色方式](docs/inputs.md#bar-fill)。

## 先跑通第一张图

准备 Git 和 Python 3.11–3.13。没有 Git 也可以[下载 ZIP](https://github.com/532025497/sports-sci-figures/archive/refs/heads/main.zip)，解压后在含 `SKILL.md` 的目录打开终端，跳过前两行。

**macOS / Linux**

~~~bash
git clone https://github.com/532025497/sports-sci-figures.git
cd sports-sci-figures
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/plot_aggregates.py examples/activity.json --output build/figures --work build/checks
~~~

**Windows PowerShell**

~~~powershell
git clone https://github.com/532025497/sports-sci-figures.git
Set-Location sports-sci-figures
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/plot_aggregates.py examples/activity.json --output build/figures --work build/checks
~~~

首次运行可能需要建立字体缓存。Windows 如果安装的是 Python 3.12，请将 `-3.13` 改为 `-3.12`。

| 打开哪个文件 | 用途 |
|---|---|
| `build/figures/preview/activity.png` | 快速查看排版 |
| `build/figures/PDF/activity.pdf` | 用嵌入字体的矢量稿核对刊宽和字形 |
| `build/figures/SVG/activity.svg` | 在矢量编辑器里选中文字和线条 |
| `build/figures/TIFF/activity.tif` | 600 dpi RGB，LZW 无损压缩 |
| `build/checks/activity.gray.png` | 从导出 PDF 生成的灰度校样，供人工核对明暗、点形和参考线 |
| `build/checks/activity.json` | 核对来源、字号、SVG 坐标、TIFF 像素和成品校验值 |

复现上面的双面板图和地区汇总点，可用同一解释器运行下面两条命令。

~~~bash
python scripts/plot_aggregates.py examples/targets.json --output build/figures --work build/checks
python scripts/plot_aggregates.py examples/regions.json --output build/figures --work build/checks
~~~

## 换成自己的结果

1. 在[图谱](docs/gallery.md)找一个版式，复制对应的 JSON 到自己的项目。只有分箱计数时从[直方图](examples/distribution.json)开始，有分组比例时从[构成图](examples/composition.json)开始。
2. 替换图名、来源、组别、单位和数值。填入实际的区间上下限。示例中 `status` 为 `illustration`，成图会注明演示用途。只有已经审核过的本研究汇总值才用 `approved_aggregate`。详见[来源与字段说明](docs/inputs.md)。
3. 用新文件路径运行上面的命令。成品和检查记录放在同一磁盘的两个独立目录。检查图注、原表和最终刊宽后再交稿。

**先试一个小错误。** 在 `activity.json` 副本中把 B 面板第一条曲线的首个 `y` 值从 `1.58` 改成 `1.57`，保留 A 面板不变。运行后会看到 `curve estimates differ from matrix row`。这个检查由 `matrix_row` 启用，能发现两幅图之间的转录差异。两处同时填错仍需要回原表核查。

## 作为 Codex 技能使用

在已下载的仓库目录执行下面的命令。默认位置为 `~/.agents/skills/sports-sci-figures`。它只将技能文件复制到个人技能目录，若已有同名目录会停止。依赖仍使用上面安装的 Python 环境。Windows 可把命令开头的 `python` 换成 `.\.venv\Scripts\python.exe`。

~~~bash
python scripts/install_skill.py
~~~

新开会话后可以直接输入以下请求。

> 用 `$sports-sci-figures` 读取这份汇总表。先核对单位、分母和参照组，再用蓝橙配色画英文多面板图。保留 JSON，导出 PDF、SVG 和 600 dpi TIFF。如果缺少区间上下限，先列出缺项。

技能名为 **`$sports-sci-figures`**，注意 `sports` 和 `sci` 之间有连字符。只用命令行时可跳过安装技能这一步。

## 核查与限制

程序检查预设的输入约束、画布边界、部分文字冲突、SVG 的数据坐标和标签、PDF 字体和位图，以及写出后重新读取的 TIFF 像素。也可以[检查局部参考线](docs/inputs.md#局部验线)。数值来源、权重、研究设计、效应方向及期刊要求仍须人工核对。SVG 在其他设备上可能替换字体，请以 PDF 为准。

~~~bash
python -m unittest discover -s tests -v
~~~

欢迎用最小模拟数据提交 [Issue](https://github.com/532025497/sports-sci-figures/issues)。请写明 Python 版本、命令和预期结果，勿附个体数据、未发表文稿或受限图件。

## 来源和许可

这个独立绘图模块从体育科研工作流中整理出来。50 张文献图复刻练习帮助我们发现了遮挡、缩印和跨面板数值不一致等问题。仓库提供可复用的检查方法和原创模拟示例，文献图片、原始数据及个人论文留在项目之外。

分组柱、独立图例和印刷校样的设计参考了 [Chen Liu 的 figures4papers](https://github.com/ChenLiu-1996/figures4papers)。[对照说明](docs/design.md)记录了选择和取舍。制图思路也参考了 [FL-Bin 的 sportsci-workflow](https://github.com/FL-Bin/sportsci-workflow/tree/257484f22c927b26ac33e44699f4a5c973a3c33e/skills/sportsci-figures)。两者可独立使用，详见[来源与依赖](THIRD_PARTY_NOTICES.md)。本仓库采用 [MIT License](LICENSE)。
