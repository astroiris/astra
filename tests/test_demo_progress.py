"""Regression test | 确认示例入口实际执行了循环。"""

import runpy
import sys
import time
from pathlib import Path


def test_all_demos(monkeypatch, capsys):
    demo = Path(__file__).resolve().parents[1] / "examples" / "demo_progress.py"
    monkeypatch.setattr(sys, "argv", [str(demo), "all"])
    monkeypatch.setattr(time, "sleep", lambda _: None)
    runpy.run_path(str(demo), run_name="__main__")

    output = capsys.readouterr().out
    assert "Frame 1: A.fits" in output
    assert "t = 360 s, flux = 1.00" in output
    assert "Frame mean = 4.0" in output
    assert "Processing image 099.fits" in output
