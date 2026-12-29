# ASTRA 入门指南

[返回项目首页](README.md) · [安装](#安装与验证) · [进度条](#给循环加进度条) · [绘图](#画第一张光变曲线) · [子图编号](#排列子图并自动编号) · [示例脚本](#运行仓库示例)

ASTRA 是一个用于天文数据处理的 Python 工具包。你可以用它跟踪一批观测数据的处理进度，也可以给已有的 Matplotlib 绘图函数设置统一的画幅和字体。

下面的 Python 示例都可以单独运行。示例使用模拟数据，不需要下载 FITS 文件。终端命令请在终端里运行，Python 代码可以保存为 `.py` 文件或粘贴到 Notebook 中。

## 安装与验证

准备 Python 3.10 或更新版本和 Git。如果使用 Conda，先激活你准备运行 ASTRA 的环境。普通使用和本地开发任选一种安装方式。

### 从 GitHub 安装

```bash
python -m pip install git+https://github.com/astroiris/astra.git
```

发行包名是 `astroiris-astra`，代码里用 `import astra`。在终端验证安装：

```bash
python -c "import astra as ast; print(ast.__version__); ast.hello()"
```

当前版本的输出如下。

```text
0.1.0
Hello, Iris. Welcome to ASTRA.
```

### 在本地开发

如果你要修改代码或运行仓库中的示例，先克隆仓库。已经有本地仓库时，直接进入它的根目录，跳过前两行。

```bash
git clone https://github.com/astroiris/astra.git
cd astra
python -m pip install -e ".[dev]"
python -m pytest -q
```

`-e` 表示可编辑安装。修改 `src/astra/` 里的 Python 代码后，重新启动脚本或 Notebook 内核就能使用新代码。

## 给循环加进度条

### 直接遍历一组文件

从 `astra.log` 导入 `progress`，把原来的 `for name in files` 改成 `for name in progress(files)`。这里用短暂等待模拟单帧处理时间。

```python
from time import sleep
from astra.log import progress

files = ["A.fits", "B.fits", "C.fits"]
for i, name in enumerate(progress(files), start=1):
    print(f"Frame {i}: {name}")
    sleep(0.3)
```

在交互式终端里，进度条会显示开始时间、百分比、已完成数量和预计结束时间。普通 `print()` 会出现在进度条上方。处理完三帧后会看到 `3/3`、`Process done.` 和总耗时。

列表、`range` 和 NumPy 数组可以自动获取长度。对于形状为 `(帧数, 高度, 宽度)` 的数组，每次循环取出一帧。

### 给已有函数加装饰器

从 `astra.decorators` 导入装饰器版本的 `progress`。只在函数定义上方写一次 `@progress`，此后每次调用都会从头计数。

```python
from astra.decorators import progress

@progress
def processing(files):
    for i, name in enumerate(files, start=1):
        print(f"Frame {i}: {name}")
    return len(files)

print(processing(["J1.fits", "J2.fits"]))
print(processing(["H1.fits", "H2.fits", "H3.fits"]))
```

两次调用会分别显示 `2/2` 和 `3/3`。装饰器默认追踪第一个参数，跳过方法的 `self` 和 `cls`。如果函数写成 `processing(band, files)`，用 `@progress(target="files")` 指定要追踪的参数。

装饰器会包装传入的对象。`len(files)`、`files[0]` 和切片仍交给原对象处理。直接遍历 `files` 或使用 `enumerate(files)` 都会更新进度。`range(len(files))` 只遍历索引，无法触发追踪。如果代码依赖原始对象的具体类型，建议使用上面的循环写法。

### 同时遍历观测时间和流量

`zip()`、生成器和 `enumerate()` 本身没有长度。把它们传给 `progress()` 时，用 `total` 填入预计项数，就能逐项读取数据。

```python
from astra.log import progress

times = [0, 120, 240]
flux = [1.00, 0.98, 0.99]
pairs = zip(times, flux, strict=True)

for t, value in progress(pairs, total=len(times)):
    print(f"t = {t} s, flux = {value:.2f}")
```

`strict=True` 会在两组数据长度不一致时抛出异常。`total` 只用于计算进度，实际数量不同仍会遍历全部数据，并在结束时提示差异。中途退出或迭代发生异常时不会打印完成提示。装饰器也支持 `@progress(total=3)`。

## 画第一张光变曲线

在函数上方写 `@ast.plot.paper()`，在函数里用 `plt.subplots()` 新建图。下面的例子把轨道相位放在横轴，把相对流量放在纵轴。

```python
import matplotlib.pyplot as plt
import astra as ast

@ast.plot.paper(column=1)
def lightcurve(phase, flux):
    fig, ax = plt.subplots()
    ax.plot(phase, flux, "o-", color="teal")
    ax.set_title("J band")
    ax.set_xlabel("Orbital phase")
    ax.set_ylabel("Relative flux")
    return fig

fig = lightcurve([0.0, 0.1, 0.2, 0.3, 0.4], [1.0, 0.99, 0.91, 0.99, 1.0])
fig.savefig("lightcurve.png")
plt.close(fig)
```

运行后，当前工作目录会生成 `lightcurve.png`。图宽 88 mm，宽高比 1.4，字号 8 pt，导出分辨率 600 DPI。想在桌面窗口里查看，可在 `plt.close(fig)` 前加上 `plt.show()`。

### 切换用途

只需替换函数上方的装饰器。线型、颜色、坐标范围和数据处理仍由绘图函数决定。

| 用途 | 装饰器 | 画幅 | 默认基准字号 | 预览 / 导出 DPI |
| --- | --- | --- | --- | --- |
| 论文单栏 | `@ast.plot.paper()` | 88 mm 宽 | 8 pt | 150 / 600 |
| 论文双栏单图 | `@ast.plot.paper(column=2)` | 180 mm 宽 | 16.36 pt | 150 / 600 |
| 论文双栏并排两图 | `@ast.plot.paper(column=2, panels=(1, 2))` | 180 mm 宽 | 8 pt | 150 / 600 |
| 学术汇报 | `@ast.plot.pre()` | 12 × 6.75 英寸，16∶9 | 18 pt | 120 / 300 |
| 日常分析 | `@ast.plot.analyze()` | 8 × 6 英寸，4∶3 | 12 pt | 100 / 150 |

### 选择字号和字体

- 论文图以 `fontsize=8` 为单栏基准。默认 `alpha=1`，字号随每列参考宽度等比例变化。若双栏单图也需要固定 8 pt，用 `@ast.plot.paper(column=2, alpha=0)`。取 `alpha=0.5` 时约为 11.44 pt。
- 论文模式依次尝试 Helvetica、Arial、Liberation Sans、DejaVu Sans。可用 `font="STIXGeneral"` 指定已安装的字体。中文标签会尝试用本机的 Noto Sans CJK SC 等字体补全。
- 汇报和分析模式默认使用 DejaVu Sans，支持 `figsize=(宽, 高)`（英寸）、`font` 和 `fontsize`。三种模式都支持 `preview_dpi` 和 `dpi`。

通过 pyplot 在装饰器内部新建的图，在函数返回后仍保留 PNG 导出设置。显式指定的 `figsize`、`fontsize` 和 `fig.savefig(..., dpi=300)` 等参数优先。需要保持精确画幅时，请避免使用会重新裁剪图片的 `bbox_inches="tight"`。

## 排列子图并自动编号

`column=2` 选择双栏论文宽度，`panels=(2, 3)` 指定 **2 行 3 列**。用 `ast.plot.subplots()` 创建子图时，行列数直接取自装饰器。

```python
import matplotlib.pyplot as plt
import astra as ast

@ast.plot.paper(column=2, panels=(2, 3))
def plot_bands():
    fig, axes = ast.plot.subplots(sharex=True, sharey=True, squeeze=False)
    phase = [0.0, 0.1, 0.2, 0.3, 0.4]
    bands = ["g", "r", "i", "z", "J", "H"]
    for i, (ax, band) in enumerate(zip(axes.flat, bands)):
        flux = [1.0, 0.99, 0.90 + 0.01 * i, 0.99, 1.0]
        ax.plot(phase, flux, "o-")
        ax.set_title(f"{band} band")
    fig.supxlabel("Orbital phase")
    fig.supylabel("Relative flux")
    return fig

fig = plot_bands()
fig.savefig("bands.png")
plt.close(fig)
```

打开 `bands.png`，可以看到标题按网格位置逐行编号。

| 第一列 | 第二列 | 第三列 |
| --- | --- | --- |
| (a) g band | (b) r band | (c) i band |
| (d) z band | (e) J band | (f) H band |

- 多图默认编号，单图默认不编号。在 `paper()` 中传入 `panel_labels=False` 可关闭编号，传入 `panel_labels=True` 可为单图开启编号。
- 标题默认在图外左侧。没有标题时只显示编号，已有的 `(a)` 或 `（a）` 等手写编号会保留。超过 `(z)` 后依次使用 `(aa)`、`(ab)`。
- `squeeze=False` 让 `axes` 始终保持二维，可用 `axes[0, 1]` 访问第一行第二列。若用原生 `plt.subplots(m, n)`，请让行列数与 `panels` 一致。
- 增加行数时画布增高，字号不变。每列参考宽度按总宽度扣除列间距后等分，间距按 4 mm 估算。字号为 `fontsize × (每列参考宽度 / 88 mm) ** alpha`。
- 元组写法默认按单个子图宽高比 1.4 估算总高度。显式传入 `ratio` 会固定整张画布的宽高比。例如 `column=2, panels=(1, 2), ratio=2.4` 对应 180 × 75 mm。旧写法 `panels=2` 仍表示一行两列，保留整图宽高比 1.4。

### 数据组数变化时自动增加行数

临时绘图也可以用 `with`。下面的例子有 5 组数据，每行放 2 张，自动生成 3 行并隐藏最后一个空位。

```python
from math import ceil
import matplotlib.pyplot as plt
import astra as ast

series = [[1, 3, 2], [3, 2, 1], [2, 1, 4], [4, 3, 1], [1, 2, 3]]
cols = 2
rows = ceil(len(series) / cols)
with ast.plot.paper(column=2, panels=(rows, cols)):
    fig, axes = ast.plot.subplots(squeeze=False)
    for ax, values in zip(axes.flat, series):
        ax.plot(values)
    for ax in axes.flat[len(series):]:
        ax.set_visible(False)

fig.savefig("series.png")
plt.close(fig)
```

隐藏空位会同时隐藏它的编号，其余位置的编号保持不变。退出 `with` 后，Matplotlib 恢复原来的设置。

## 运行仓库示例

在克隆的仓库根目录中运行。示例文件保存在 [examples](examples/) 目录下。

| 命令 | 可以看到什么 |
| --- | --- |
| `python examples/demo_decorator.py` | 用装饰器跟踪三帧模拟数据 |
| `python examples/demo_progress.py` | 列表、数组、星表和字典的快速示例 |
| `python examples/demo_progress.py paired` | 观测时间与流量配对 |
| `python examples/demo_progress.py stream` | 逐帧生成模拟图像 |
| `python examples/demo_progress.py all` | 全部进度条示例，包含约 30 秒的 100 帧任务 |
| `python examples/demo_plotting.py` | 在 `examples/plot_output/` 生成六张 PNG，包括六波段子图 |
