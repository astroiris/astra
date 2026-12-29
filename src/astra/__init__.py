"""
ASTRA - Astronomical Software Toolkit for Research and Analysis

天文研究与分析软件工具集
"""

from importlib.metadata import version

from . import plotting as plot


# ============================================================
# Package Metadata | 软件包元数据
# ============================================================

# Package version | 自动读取软件包版本号
# 版本号由 pyproject.toml 统一管理
__version__ = version("astroiris-astra")


# ============================================================
# Basic Functions | 基础功能
# ============================================================

def hello():
    """
    Display a welcome message.
    显示欢迎信息，用于验证 Astra 是否成功安装。
    """

    print("Hello, Iris. Welcome to ASTRA.")
