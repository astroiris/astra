"""Plot styles | 校验排版、实际导出尺寸和绘图环境的恢复。"""

from io import BytesIO

import matplotlib as mpl
import pytest
from PIL import Image

import astra as ast

mpl.use("Agg")
import matplotlib.pyplot as plt


@pytest.fixture(autouse=True)
def plotting_environment():
    # Different defaults make leaked settings visible | 使用不同的外部参数检查隔离性
    with mpl.rc_context({"font.size": 11, "savefig.dpi": 97}):
        yield
        plt.close("all")


def test_paper_png_after_return():
    @ast.plot.paper()
    def draw():
        fig, ax = plt.subplots()
        ax.set_xlabel("Time (d)")
        return fig

    fig = draw()
    assert fig.dpi == 150
    assert fig.axes[0].xaxis.label.get_fontsize() == 8
    assert mpl.rcParams["font.size"] == 11
    assert mpl.rcParams["savefig.dpi"] == 97

    # Inspect the saved PNG | 读取导出的像素尺寸和分辨率
    buffer = BytesIO()
    fig.savefig(buffer, format="png")
    with Image.open(buffer) as image:
        assert image.format == "PNG"
        assert image.info["dpi"] == pytest.approx((600, 600), abs=0.02)
        assert image.width == pytest.approx(88 / 25.4 * 600, abs=1)
        assert image.height == pytest.approx(88 / 25.4 / 1.4 * 600, abs=1)


@pytest.mark.parametrize(
    "options, size",
    [
        ({}, 8 * 180 / 88),
        ({"alpha": 0}, 8),
        ({"alpha": 0.5}, 8 * (180 / 88) ** 0.5),
        ({"panels": 2}, 8),
    ],
)
def test_double_column_typography(options, size):
    @ast.plot.paper(column=2, **options)
    def draw():
        fig, axes = plt.subplots(1, options.get("panels", 1), squeeze=False)
        for ax in axes.flat:
            ax.plot([0, 1], label="Flux")
            ax.set_xlabel("Time (d)")
            ax.legend()
        return fig, axes

    fig, axes = draw()
    assert fig.get_figwidth() * 25.4 == pytest.approx(180)
    if "panels" not in options:
        assert fig.get_figwidth() / fig.get_figheight() == pytest.approx(1.4)
    for ax in axes.flat:
        assert ax.xaxis.label.get_fontsize() == pytest.approx(size)
        assert ax.get_xticklabels()[0].get_fontsize() == pytest.approx(size)
        assert ax.get_legend().get_texts()[0].get_fontsize() == pytest.approx(size)


def test_user_settings_take_precedence():
    @ast.plot.paper()
    def draw():
        fig, ax = plt.subplots(figsize=(5, 3))
        ax.set_ylabel("Magnitude", fontsize=13)
        (line,) = ax.plot([0, 1], color="tomato", linewidth=2.5)
        return fig, ax, line

    fig, ax, line = draw()
    assert fig.get_size_inches() == pytest.approx((5, 3))
    assert ax.yaxis.label.get_fontsize() == 13
    assert line.get_color() == "tomato"
    assert line.get_linewidth() == 2.5


def test_paper_restores_settings_on_error():
    @ast.plot.paper()
    def draw():
        assert mpl.rcParams["font.size"] == 8
        raise RuntimeError("plot failed")

    with pytest.raises(RuntimeError, match="plot failed"):
        draw()
    assert mpl.rcParams["font.size"] == 11
    assert mpl.rcParams["savefig.dpi"] == 97


def test_custom_font_and_ratio():
    with ast.plot.paper(ratio=2, font="STIXGeneral", fontsize=9):
        fig, ax = plt.subplots()
        title = ax.set_title("(a) J band")
        ax.set_ylabel("Relative flux")
    assert fig.get_figheight() == pytest.approx(44 / 25.4)
    assert ax.get_title(loc="left") == "(a) J band"
    assert title.get_fontfamily()[0] == "STIXGeneral"
    assert title.get_fontsize() == ax.yaxis.label.get_fontsize() == 9


@pytest.mark.parametrize("shape", [(1, 1), (1, 2), (2, 1), (2, 2), (2, 3), (3, 2)])
def test_panel_grid(shape):
    @ast.plot.paper(column=2, panels=shape)
    def draw():
        return ast.plot.subplots(sharex=True, squeeze=False)

    rows, cols = shape
    fig, axes = draw()
    assert axes.shape == shape
    assert len(fig.axes) == rows * cols
    panel_width = (180 - 4 * (cols - 1)) / cols
    height = rows * panel_width / 1.4 + 4 * (rows - 1)
    assert fig.get_size_inches() * 25.4 == pytest.approx((180, height))
    for ax in axes.flat:
        assert ax.xaxis.label.get_fontsize() == pytest.approx(8 * panel_width / 88)
    if axes.size > 1:
        assert axes.flat[0].get_shared_x_axes().joined(axes.flat[0], axes.flat[-1])


def test_grid_override_and_legacy_integer():
    with ast.plot.paper(column=2, panels=(2, 3), ratio=2, alpha=0, dpi=150):
        fig, axes = ast.plot.subplots()
    assert axes.shape == (2, 3)
    assert axes[1, 2].yaxis.label.get_fontsize() == 8
    buffer = BytesIO()
    fig.savefig(buffer)
    with Image.open(buffer) as image:
        assert image.size == pytest.approx((180 / 25.4 * 150, 90 / 25.4 * 150), abs=1)

    with ast.plot.paper(column=2, panels=2):
        fig, axes = ast.plot.subplots()
    assert axes.shape == (2,)
    assert fig.get_figwidth() / fig.get_figheight() == pytest.approx(1.4)


def test_panel_grid_restored_after_exception():
    with ast.plot.paper(panels=(2, 1)):
        with pytest.raises(RuntimeError):
            with ast.plot.paper(panels=(1, 3)):
                assert ast.plot.subplots(squeeze=False)[1].shape == (1, 3)
                raise RuntimeError("interrupted")
        assert ast.plot.subplots(squeeze=False)[1].shape == (2, 1)
        assert plt.subplots(squeeze=False)[1].shape == (1, 1)
    assert ast.plot.subplots(squeeze=False)[1].shape == (1, 1)


@pytest.mark.parametrize(
    "panels", [(2,), (2, 3, 1), (0, 1), (2, -1), (1.5, 2), (True, 1), (1, 23), "2x2"]
)
def test_invalid_panel_grid(panels):
    with pytest.raises(ValueError, match="panels"):
        ast.plot.paper(panels=panels)


def test_independent_exports_after_nested_styles():
    original_hooks = list(mpl.rcParams["figure.hooks"])
    with mpl.rc_context({"savefig.format": "svg", "savefig.bbox": "tight"}):
        with ast.plot.paper(dpi=200, preview_dpi=90):
            outer = plt.figure()
            with ast.plot.paper(column=2, dpi=120):
                inner = plt.figure()
            assert mpl.rcParams["savefig.dpi"] == 200

        assert outer.dpi == 90
        for fig, options, dpi in (
            (outer, {}, 200), (inner, {}, 120), (outer, {"dpi": 72}, 72),
        ):
            buffer = BytesIO()
            fig.savefig(buffer, **options)
            with Image.open(buffer) as image:
                assert image.format == "PNG"
                assert image.info["dpi"][0] == pytest.approx(dpi, abs=0.02)
                assert image.width == pytest.approx(fig.get_figwidth() * dpi, abs=1)

        assert mpl.rcParams["savefig.format"] == "svg"
        assert mpl.rcParams["savefig.bbox"] == "tight"
        assert mpl.rcParams["figure.hooks"] == original_hooks
        untouched = BytesIO()
        plt.figure().savefig(untouched)
        assert b"<svg" in untouched.getvalue()


@pytest.mark.parametrize(
    "options",
    [
        {"column": 3}, {"panels": 0}, {"panels": 1.5}, {"ratio": 0},
        {"fontsize": -1}, {"alpha": 1.5}, {"dpi": float("nan")},
        {"font": "Astra Missing Font"},
        {"panel_labels": "false"},
    ],
)
def test_invalid_options(options):
    with pytest.raises(ValueError):
        with ast.plot.paper(**options):
            pass


@pytest.mark.parametrize(
    "style, figsize, pts, preview, dpi",
    [
        (ast.plot.pre, (12, 6.75), (18, 22, 20, 16), 120, 300),
        (ast.plot.analyze, (8, 6), (12, 14, 14, 11), 100, 150),
    ],
)
def test_screen_styles(style, figsize, pts, preview, dpi):
    @style()
    def draw():
        fig, ax = plt.subplots()
        ax.plot([1, 2], label="Flux")
        title = ax.set_title("J band")
        label = ax.set_xlabel("Phase")
        legend = ax.legend().get_texts()[0]
        return fig, (ax.get_xticklabels()[0], title, label, legend)

    fig, labels = draw()
    assert fig.get_size_inches() == pytest.approx(figsize)
    assert fig.dpi == preview
    assert tuple(text.get_fontsize() for text in labels) == pts
    output = BytesIO()
    fig.savefig(output)
    with Image.open(output) as image:
        assert image.size == tuple(round(side * dpi) for side in figsize)
        assert image.info["dpi"][0] == pytest.approx(dpi, abs=0.02)


def test_panel_labels_follow_row_order_and_preserve_titles():
    @ast.plot.paper(column=2, panels=(2, 3))
    def draw():
        fig, axes = ast.plot.subplots()
        title = axes[0, 0].set_title("J band", fontsize=10, fontweight="bold")
        axes[1, 0].set_title("H band")
        return fig, axes, title

    expected = ["(a) J band", "(b)", "(c)", "(d) H band", "(e)", "(f)"]
    fig, axes, title = draw()
    assert [ax.get_title(loc="left") for ax in axes.flat] == expected
    assert title.get_fontsize() == 10
    assert title.get_fontweight() == "bold"

    # Repeated saves and function calls | 重复保存不叠加编号，新图重新从 (a) 开始
    for _ in range(2):
        fig.savefig(BytesIO(), dpi=90)
    assert [ax.get_title(loc="left") for ax in axes.flat] == expected
    _, other, _ = draw()
    assert [ax.get_title(loc="left") for ax in other.flat] == expected


def test_existing_panel_label_is_not_duplicated():
    with ast.plot.paper(column=2, panels=(1, 2)):
        _, (left, right) = ast.plot.subplots()
        left.set_title("(a) J band")
        right.set_title("（b）H band")
    assert left.get_title(loc="left") == "(a) J band"
    assert right.get_title(loc="left") == "（b）H band"


def test_panel_labels_use_slot_not_creation_order():
    with ast.plot.paper(column=2, panels=(7, 4)):
        fig = plt.figure()
        last = fig.add_subplot(7, 4, 27)
        previous = fig.add_subplot(7, 4, 26)
        first = fig.add_subplot(7, 4, 1)
        first.set_visible(False)
    assert previous.get_title(loc="left") == "(z)"
    assert last.get_title(loc="left") == "(aa)"


def test_panel_labels_ignore_auxiliary_axes():
    with ast.plot.paper(column=2, panels=(1, 2)):
        fig, (left, right) = plt.subplots(1, 2)
        twin = left.twinx()
        bar = fig.colorbar(right.imshow([[1, 2], [3, 4]]), ax=right)
        right.set_title("Old")
        right.set_title("New")
    assert left.get_title(loc="left") == "(a)"
    assert right.get_title(loc="left") == "(b) New"
    assert twin.get_title(loc="left") == bar.ax.get_title(loc="left") == ""


@pytest.mark.parametrize(
    "options, expected",
    [
        ({}, ["Flux"]),
        ({"panel_labels": True}, ["(a) Flux"]),
        ({"panels": (2, 1), "panel_labels": False}, ["Flux", "Flux"]),
    ],
)
def test_panel_label_options(options, expected):
    with ast.plot.paper(**options):
        _, axes = ast.plot.subplots(squeeze=False)
        for ax in axes.flat:
            ax.set_title("Flux")
    assert [ax.get_title(loc="left") for ax in axes.flat] == expected
