"""Export synthetic light curves | 用模拟双星光变曲线比较论文、汇报和分析画幅。"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

import astra as ast


def lightcurve(ax, title, depth, color, seed=42, *, legend=True):
    # Synthetic data only | 固定随机种子，便于用相同的模拟数据对比画幅
    rng = np.random.default_rng(seed)

    def model(phase):
        primary = np.exp(-0.5 * ((phase - 0.22) / 0.041) ** 2)
        secondary = np.exp(-0.5 * ((phase - 0.72) / 0.054) ** 2)
        return 1 - depth * (primary + 0.49 * secondary)

    x = np.linspace(0, 1, 500)
    phase = rng.uniform(0, 1, 75)
    error = rng.uniform(0.002, 0.004, phase.size)
    flux = model(phase) + rng.normal(0, error)

    # Plot details belong to the caller | 数据配色、线型与坐标轴由原函数控制
    scale = plt.rcParams["font.size"] / 8
    ax.plot(x, model(x), color=color, lw=1.25 * scale, label="Model")
    ax.errorbar(
        phase, flux, yerr=error, fmt="o", color="#20374d", ecolor="#92a4b1",
        ms=2.9 * scale, mec="white", mew=0.4 * scale, elinewidth=0.7 * scale,
        label="Simulated data",
    )
    ax.set_title(title, fontweight="bold")
    ax.set(xlim=(0, 1), ylim=(0.88, 1.02), xlabel="Orbital phase")
    ax.set_yticks(np.linspace(0.90, 1.00, 6))
    ax.tick_params(direction="in", top=True, right=True, length=3 * scale, width=0.65 * scale)
    for spine in ax.spines.values():
        spine.set_linewidth(0.65 * scale)
    if legend:
        ax.legend(loc="lower right", frameon=False)


def draw_j_band():
    fig, ax = plt.subplots()
    lightcurve(ax, "J band", 0.10, "#07857d")
    ax.set_ylabel("Relative flux")
    return fig


@ast.plot.paper(column=1)
def single():
    return draw_j_band()


@ast.plot.paper(column=2)
def double():
    return draw_j_band()


@ast.plot.pre()
def presentation():
    return draw_j_band()


@ast.plot.analyze()
def analysis():
    return draw_j_band()


@ast.plot.paper(column=2, panels=(1, 2), ratio=2.4)
def pair():
    fig, (left, right) = ast.plot.subplots(sharey=True)
    lightcurve(left, "J band", 0.10, "#07857d")
    lightcurve(right, "H band", 0.085, "#c15b28", seed=43)
    left.set_ylabel("Relative flux")
    return fig


@ast.plot.paper(column=2, panels=(2, 3))
def grid():
    # Specify the grid once | 子图行列数直接来自装饰器
    fig, axes = ast.plot.subplots(sharex=True, sharey=True, squeeze=False)
    bands = ("g", "r", "i", "z", "J", "H")
    colors = ("#2178ad", "#007d81", "#538239", "#b9790b", "#c15b28", "#93486d")
    for i, (ax, band, color) in enumerate(zip(axes.flat, bands, colors)):
        # Automatic labels | 只写波段名，Astra 根据行列位置添加 (a)、(b) 等编号
        title = f"{band} band"
        lightcurve(ax, title, 0.104 - 0.006 * i, color, seed=42 + i, legend=i == 0)
        ax.label_outer()
    for ax in axes.flat[len(bands):]:
        ax.set_visible(False)
    for ax in axes[:, 0]:
        ax.set_ylabel("Relative flux")
    return fig


if __name__ == "__main__":
    # File export only | 示例脚本无需桌面环境
    plt.switch_backend("Agg")
    output = Path(__file__).resolve().parent / "plot_output"
    output.mkdir(exist_ok=True)
    for draw in (single, double, pair, grid, presentation, analysis):
        figure = draw()
        path = output / f"{draw.__name__}.png"
        figure.savefig(path)
        plt.close(figure)
        print(path)
