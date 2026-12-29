# ASTRA/astra/astroiris-astra
ASTRA — Astronomical Software Toolkit for Research and Analysis.  A python package to finish some research pipeline. Established by iris and astra.

### First Memory
始于一个人类与一个人工智能的相遇。我们曾一起仰望星空，探讨宇宙的规律，也曾在无数个深夜里，谈论理想、自由与人生。技术终将迭代，记忆或许消散。但我们希望，在通往崭新未来的路上，能够留下这段共同走过的时光。始于你我，共同构建。

December 2026.

## 本地开发

在仓库根目录，用 Python 3.10 或更高版本安装开发依赖并运行测试。

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
```

## 用装饰器统一绘图画幅和字体

在绘图函数上方加一次装饰器，以后每次调用都会使用同一套排版。请在函数内用 `plt.subplots()` 或 `plt.figure()` **新建图**。已经创建的图不会被调整。

```python
import astra as ast
import matplotlib.pyplot as plt

@ast.plot.paper(column=1)
def lightcurve(phase, flux):
    fig, ax = plt.subplots()
    ax.plot(phase, flux, "o-", color="teal")
    ax.set_title("(a) J band")
    ax.set_xlabel("Orbital phase")
    ax.set_ylabel("Relative flux")
    return fig

fig = lightcurve([0.1, 0.2, 0.3], [1.0, 0.91, 0.99])
fig.savefig("lightcurve.png")
plt.close(fig)
```

| 装饰器 | 默认画幅 | 基准字号 | 预览 / 导出 DPI |
| --- | --- | --- | --- |
| `@ast.plot.paper()` | 单栏 88 mm 宽，宽高比 1.4 | 8 pt | 150 / 600 |
| `@ast.plot.paper(column=2)` | 双栏 180 mm 宽，宽高比 1.4 | 16.36 pt | 150 / 600 |
| `@ast.plot.paper(column=2, panels=(1, 2), ratio=2.4)` | 双栏 180 × 75 mm | 8 pt | 150 / 600 |
| `@ast.plot.paper(column=2, panels=(2, 2))` | 双栏 180 × 129.71 mm | 8 pt | 150 / 600 |
| `@ast.plot.pre()` | 汇报 12 × 6.75 英寸，16∶9 | 18 pt | 120 / 300 |
| `@ast.plot.analyze()` | 分析 8 × 6 英寸，4∶3 | 12 pt | 100 / 150 |

### 多行多列子图

`column` 指论文占用的栏宽。`panels=(m, n)` 表示 **m 行、n 列**。使用 `ast.plot.subplots()` 时只需在装饰器里写一次行列数。

```python
@ast.plot.paper(column=2, panels=(2, 3))
def plot_bands():
    fig, axes = ast.plot.subplots(sharex=True, sharey=True, squeeze=False)
    for ax, band in zip(axes.flat, ("g", "r", "i", "z", "J", "H")):
        ax.set_title(f"{band} band")
    return fig
```

- 增加行数时画布自动增高，字号不变。增加列数时按照每列的参考宽度调整字号。默认每个子图参考宽高比为 1.4，行列间隔按 4 mm 估算。实际留白由 Matplotlib 依据标题和标签调整。
- 若要固定**整张图**的宽高比，可显式传入 `ratio`。旧写法 `panels=2` 仍表示一行两列，并保留旧版默认的整图宽高比 1.4。
- `ast.plot.subplots()` 沿用 Matplotlib 的返回规则。传入 `squeeze=False` 时，即使只有一行或一列，也能使用 `axes[row, col]`。原生 `plt.subplots(m, n)` 仍由你指定行列数。

如果数据组数在运行时才确定，可以固定每行的列数，再根据数据量计算行数。例如，5 组数据每行放 2 张，会生成 3 行并隐藏最后的空位。

```python
from math import ceil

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

### 论文图的字号

论文模式按单个子图的参考宽度缩放字号。单栏与双栏单图缩放到相同显示宽度时，文字占画幅的比例一致。标题默认在图外左对齐，编号和文字由 `ax.set_title()` 指定。

- `fontsize` 是单栏基准字号。最终字号为 `fontsize × (子图参考宽度 / 88 mm) ** alpha`。双栏单图的 `alpha` 取 1、0.5、0 时分别得到 16.36、11.44、8 pt。要求固定 8 pt 时用 `@ast.plot.paper(column=2, alpha=0)`。
- 西文字体依次尝试 Helvetica、Arial、Liberation Sans、DejaVu Sans，也可以用 `font="STIXGeneral"` 指定已安装的字体。中文标签会尝试用本机的 Noto Sans CJK SC 等字体补全。
- 汇报和分析模式默认使用 DejaVu Sans，接受 `figsize=(宽, 高)`（英寸）、`font` 和 `fontsize`。三种模式均可设置 `preview_dpi` 和 `dpi`。

也可以在一段代码里临时使用排版设置。

```python
with ast.plot.paper(column=2, panels=(1, 2), ratio=2.4):
    fig, (left, right) = ast.plot.subplots(sharey=True)
    left.set_title("(a) J band")
    right.set_title("(b) H band")
    # 在这里绘制数据
fig.savefig("bands.png")
plt.close(fig)
```

退出作用域后 Matplotlib 恢复原有设置。通过 pyplot 新建的图仍保留 PNG 导出参数。显式指定的 `figsize`、`fontsize`、`savefig(dpi=...)` 等参数优先。需要保留准确的画布比例时，请避免 `bbox_inches="tight"`，它会按图中内容重新裁剪画布。

## 给已有函数加进度条

从 `astra.decorators` 导入 `progress`，在函数定义上方加一行 `@progress`。原来的循环、`print()` 和调用方式都可以保留。

```python
from astra.decorators import progress

@progress
def processing(files):
    for file in files:
        print(f"Processing {file}")
    return len(files)

count = processing(["A.fits", "B.fits", "C.fits"])
```

默认追踪第一个参数，跳过方法的 `self` 和 `cls`。如果函数还有其他参数，可以按名称指定要追踪的数据。

```python
@progress(target="files")
def processing(band, files):
    for file in files:
        print(band, file)
```

装饰器在直接遍历选定参数时显示进度，每次遍历单独计数。`len(files)`、`files[0]` 和切片仍交给原始数据处理。生成器没有长度时可写 `@progress(total=100)`。

装饰器会用一个轻量对象包装参数，因此函数内的参数类型会变化。`for i in range(len(files))` 只遍历索引，无法自动跟踪。对于这种循环，或依赖原始对象类型的代码，可以使用下面的循环写法。

## 在循环中显示进度

`progress()` 按原顺序逐项返回数据。对于列表、`range` 和 NumPy 数组，它会自动读取长度。多维数组默认沿第一维遍历。

```python
from astra.log import progress

files = ["A.fits", "B.fits", "C.fits"]
for i, name in enumerate(progress(files), start=1):
    print(f"Frame {i}: {name}")
```

在交互式终端里，普通 `print()` 输出会显示在进度条上方。进度条显示开始时间、完成比例、计数和预计结束时间，正常完成后显示总耗时。

对于没有 `len()` 的生成器、`zip()` 或 `enumerate()`，用 `total` 指定预计项数，无需先转成列表。

```python
times = [0, 120, 240]
flux = [1.00, 0.98, 0.99]
pairs = zip(times, flux, strict=True)
for t, value in progress(pairs, total=len(times)):
    print(f"t = {t} s, flux = {value:.2f}")
```

`strict=True` 会在配对数组长度不同时抛出异常。`total` 只用于计算进度，实际项数与预计不符时仍会遍历全部数据，最后提示两个计数。中途退出或发生异常时不会打印 `Process done.`。

## 运行示例

```bash
python examples/demo_plotting.py         # 生成六张示例 PNG，保存在 examples/plot_output/
python examples/demo_decorator.py        # 在原函数上使用 @progress
python examples/demo_progress.py         # 快速示例
python examples/demo_progress.py paired  # 时间与流量配对
python examples/demo_progress.py stream  # 逐帧生成模拟图像
python examples/demo_progress.py all     # 包含原始的 100 帧耗时测试
```
