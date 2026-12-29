"""Matplotlib figure layouts | 科研绘图的画幅、字体和导出设置。"""

import re
from contextlib import contextmanager
from contextvars import ContextVar
from functools import partial
from math import isfinite
from numbers import Integral, Real

_COLUMN_MM = {1: 88, 2: 180}
_GAP_MM = 4
_PANEL_RATIO = 1.4
_PANELS = ContextVar("astra_panels", default=((1, 1), False))
_FIGURE_HOOK = f"{__name__}:_configure_figure"


def _positive(**values):
    for name, value in values.items():
        if (isinstance(value, bool) or not isinstance(value, Real)
                or not isfinite(value) or value <= 0):
            raise ValueError(f"{name} must be a finite positive number")


def _fonts(font):
    """Select installed fonts | 选择本机可用的西文和中文字体。"""
    from matplotlib import font_manager

    installed = {entry.name for entry in font_manager.fontManager.ttflist}
    if font is None:
        preferred = ("Helvetica", "Arial", "Liberation Sans", "DejaVu Sans")
        font = next(name for name in preferred if name in installed)
    elif not isinstance(font, str) or font not in installed:
        raise ValueError(
            f"Font {font!r} is not installed. Omit font to select automatically."
        )

    cjk = (
        "Noto Sans CJK SC", "Source Han Sans SC", "Microsoft YaHei",
        "PingFang SC", "Noto Sans CJK JP", "SimHei",
    )
    fallback = next((name for name in cjk if name in installed), None)
    return [font, fallback] if fallback and fallback != font else [font]


def _savefig(save, settings, *args, **kwargs):
    import matplotlib as mpl

    with mpl.rc_context(settings):
        return save(*args, **kwargs)


def _panel_letter(index):
    """Zero-based index to a, b, ..., z, aa, ab, ... | 超过 26 幅后继续编号。"""
    letters = ""
    while index >= 0:
        index, remainder = divmod(index, 26)
        letters = chr(ord("a") + remainder) + letters
        index -= 1
    return letters


def _prefix_title(label, title):
    # Keep explicit labels and styling | 保留手写编号、字体、字号和颜色
    text = title.get_text()
    if text.startswith(label) or re.match(r"^\s*(?:\([a-z]{1,2}\)|（[a-z]{1,2}）)", text):
        return
    title.set_text(f"{label} {text}" if text else label)


def _number_panel(grid, fig):
    """Use the grid position, independent of creation order | 按网格位置逐行编号。"""
    axes = fig.axes
    if not axes:
        return
    ax = axes[-1]
    spec = ax.get_subplotspec()
    if spec is None or ax.get_label() == "<colorbar>" or ax.get_title(loc="left"):
        return
    rows, cols, first, last = spec.get_geometry()
    if (rows, cols) != grid or first != last:
        return
    # Twin axes share one cell | 同一位置的双坐标轴只编号一次
    if any(other.get_subplotspec() == spec for other in axes[:-1]):
        return
    label = f"({_panel_letter(first)})"
    title = ax.set_title(label, loc="left")
    # Reapply the prefix when ax.set_title() updates the existing Text.
    # 后续调用 ax.set_title() 时为同一个标题补上编号。
    title.add_callback(partial(_prefix_title, label))


def _configure_figure(fig):
    """Attach per-figure settings | 注册单图导出参数与子图编号。"""
    import matplotlib as mpl

    keys = ("savefig.dpi", "savefig.format", "savefig.bbox", "savefig.transparent")
    settings = {key: mpl.rcParams[key] for key in keys}
    fig.savefig = partial(_savefig, fig.savefig, settings)
    grid, labels = _PANELS.get()
    if labels:
        fig.add_axobserver(partial(_number_panel, grid))


@contextmanager
def _layout(
    figsize, font, size, dpi, preview_dpi, *, sizes=None, grid=(1, 1), panel_labels=False
):
    # Lazy import | 只用进度条时无需加载 Matplotlib
    import matplotlib as mpl

    families = _fonts(font)
    hooks = list(mpl.rcParams["figure.hooks"])
    if _FIGURE_HOOK not in hooks:
        hooks.append(_FIGURE_HOOK)

    # Text spacing scales with the type | 字号以 pt 为单位，画布边距以英寸为单位
    margin = 0.4 * size / 72
    title, label, legend = sizes or (size, size, size)
    settings = {
        "figure.hooks": hooks,
        "figure.figsize": figsize,
        "figure.dpi": preview_dpi,
        "figure.autolayout": False,
        "figure.constrained_layout.use": True,
        "figure.constrained_layout.w_pad": margin,
        "figure.constrained_layout.h_pad": margin,
        "font.family": families,
        "mathtext.fontset": "stix" if families[0].startswith("STIX") else "dejavusans",
        "font.size": size,
        "figure.titlesize": title,
        "figure.labelsize": label,
        "axes.titlelocation": "left",
        "axes.titlesize": title,
        "axes.titlepad": 0.75 * size,
        "axes.labelsize": label,
        "axes.labelpad": 0.5 * size,
        "xtick.major.pad": 0.45 * size,
        "ytick.major.pad": 0.45 * size,
        "xtick.labelsize": size,
        "ytick.labelsize": size,
        "legend.fontsize": legend,
        "legend.title_fontsize": legend,
        "savefig.dpi": dpi,
        "savefig.format": "png",
        "savefig.transparent": False,
        # Preserve the physical canvas | 避免 tight 裁剪改变成图尺寸
        "savefig.bbox": None,
    }
    with mpl.rc_context(settings):
        token = _PANELS.set((grid, panel_labels))
        try:
            yield
        finally:
            _PANELS.reset(token)


def subplots(**kwargs):
    """Create the current panel grid | 按当前 panels 创建子图，其他选项交给 Matplotlib。

    用 squeeze=False 保证 axes 始终是二维数组，可通过 axes[row, col] 访问。
    """
    from matplotlib import pyplot as plt

    grid, _ = _PANELS.get()
    return plt.subplots(*grid, **kwargs)


def _panel_shape(panels):
    if isinstance(panels, Integral):
        panels = (1, panels)
    if not isinstance(panels, tuple) or len(panels) != 2:
        raise ValueError("panels must be (rows, columns) or a positive integer")
    for count in panels:
        if isinstance(count, bool) or not isinstance(count, Integral) or count < 1:
            raise ValueError("panels must contain positive integer row and column counts")
    return int(panels[0]), int(panels[1])


def paper(
    *, column=1, ratio=None, panels=(1, 1), alpha=1, font=None, fontsize=8,
    dpi=600, preview_dpi=150, panel_labels=None,
):
    """Style a paper figure as a decorator or context manager.

    用 @ast.plot.paper() 装饰函数，或在 with ast.plot.paper(): 内创建新图。
    column 选择单栏或双栏，panels=(行数, 列数) 控制 ast.plot.subplots() 的布局。
    多子图默认按行标注 (a)、(b) 等，panel_labels 可显式开启或关闭编号。
    默认按行列数计算画布高度。显式传入 ratio 可固定整图宽高比。
    fontsize 是单栏基准字号。alpha=1 按子图宽度缩放，alpha=0 固定字号。
    """
    if (isinstance(column, bool) or not isinstance(column, Integral)
            or column not in _COLUMN_MM):
        raise ValueError("column must be 1 or 2")
    rows, cols = _panel_shape(panels)
    if panel_labels is None:
        panel_labels = rows * cols > 1
    elif not isinstance(panel_labels, bool):
        raise ValueError("panel_labels must be True, False or None")
    _positive(fontsize=fontsize, dpi=dpi, preview_dpi=preview_dpi)
    if isinstance(alpha, bool) or not isinstance(alpha, Real) or not 0 <= alpha <= 1:
        raise ValueError("alpha must be between 0 and 1")

    # Only columns affect the font scale | 增加行数时保持每列的参考宽度和字号
    width_mm = _COLUMN_MM[column]
    panel_mm = (width_mm - (cols - 1) * _GAP_MM) / cols
    if panel_mm <= 0:
        raise ValueError("Too many columns in panels for the selected paper width")
    size = fontsize * (panel_mm / _COLUMN_MM[1]) ** alpha

    # Preserve older integer calls | 旧版整数形式保留原来的整图宽高比
    if ratio is None and isinstance(panels, Integral):
        ratio = _PANEL_RATIO
    if ratio is None:
        height_mm = rows * panel_mm / _PANEL_RATIO + (rows - 1) * _GAP_MM
    else:
        _positive(ratio=ratio)
        height_mm = width_mm / ratio
    figsize = (width_mm / 25.4, height_mm / 25.4)
    return _layout(
        figsize, font, size, dpi, preview_dpi, grid=(rows, cols), panel_labels=panel_labels
    )


def _screen(figsize, font, fontsize, dpi, preview_dpi, *, typography):
    width, height = figsize
    _positive(width=width, height=height, fontsize=fontsize, dpi=dpi, preview_dpi=preview_dpi)
    # Base, title, axis label, legend | 基准字号、标题、轴标签、图例，按比例联动
    base, title, label, legend = typography
    sizes = tuple(pt * fontsize / base for pt in (title, label, legend))
    return _layout((width, height), font, fontsize, dpi, preview_dpi, sizes=sizes)


def pre(
    *, figsize=(12, 6.75), font="DejaVu Sans", fontsize=18, dpi=300, preview_dpi=120,
):
    """Presentation figures | 汇报用图，默认 16∶9，figsize 单位为英寸。"""
    return _screen(
        figsize, font, fontsize, dpi, preview_dpi, typography=(18, 22, 20, 16)
    )


def analyze(
    *, figsize=(8, 6), font="DejaVu Sans", fontsize=12, dpi=150, preview_dpi=100,
):
    """Analysis figures | 日常分析用图，默认 4∶3，figsize 单位为英寸。"""
    return _screen(
        figsize, font, fontsize, dpi, preview_dpi, typography=(12, 14, 14, 11)
    )
