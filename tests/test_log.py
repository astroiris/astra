"""Progress tests | 检查迭代行为和终端提示。"""

from datetime import datetime

import numpy as np
import pytest

from astra.log import _format_duration, _format_eta, progress


def test_array_rows(capsys):
    pixels = np.arange(12).reshape(3, 4)
    rows = list(progress(pixels))
    np.testing.assert_array_equal(rows, pixels)
    assert "Process done." in capsys.readouterr().out


def test_generator_is_lazy(capsys):
    # Only fetch the requested frame | 处理当前帧时不预读下一帧
    fetched = []

    def frames():
        for i in range(3):
            fetched.append(i)
            yield i

    tracked = progress(frames(), total=3)
    assert fetched == []
    assert next(tracked) == 0
    assert fetched == [0]
    assert list(tracked) == [1, 2]
    assert "Process done." in capsys.readouterr().out


def test_paired_arrays(capsys):
    times = [0, 120]
    flux = [1.0, 0.98]
    pairs = zip(times, flux, strict=True)
    assert list(progress(pairs, total=len(times))) == [(0, 1.0), (120, 0.98)]
    assert "Process done." in capsys.readouterr().out


def test_empty(capsys):
    assert list(progress([])) == []
    assert list(progress(iter(()), total=0)) == []
    assert capsys.readouterr().out == ""


def test_missing_total():
    with pytest.raises(TypeError, match="total"):
        list(progress(iter([1, 2])))


@pytest.mark.parametrize(
    "total, error", [(-1, ValueError), (1.5, TypeError), (True, TypeError)]
)
def test_invalid_total(total, error):
    with pytest.raises(error, match="total"):
        list(progress([1], total=total))


@pytest.mark.parametrize("total", [0, 1, 3])
def test_mismatch_preserves_every_item(total, capsys):
    assert list(progress(iter([1, 2]), total=total)) == [1, 2]
    output = " ".join(capsys.readouterr().out.split())
    assert "Process done." not in output
    assert f"Expected {total} items, processed 2" in output


def test_interruptions(capsys):
    for _ in progress(range(3)):
        break

    with pytest.raises(ValueError, match="zip"):
        list(progress(zip([1, 2], [3], strict=True), total=2))
    assert "Process done." not in capsys.readouterr().out


@pytest.mark.parametrize(
    "seconds, expected",
    [
        (0, "00:00:00"),
        (59.6, "00:01:00"),
        (86399.6, "1d 00:00:00"),
        (2 * 86400 + 3723, "2d 01:02:03"),
    ],
)
def test_duration(seconds, expected):
    assert _format_duration(seconds) == expected


def test_eta_across_new_year():
    now = datetime(2026, 12, 31, 23, 59, 59)
    assert _format_eta(now, elapsed=4, done=2, total=5) == "01-01 00:00:05"


def test_eta_out_of_range():
    now = datetime(2026, 12, 31)
    assert _format_eta(now, elapsed=1, done=1, total=10**12) == "-- -- --:--:--"
