"""Astra progress examples | 默认运行快速示例，用 all 运行全部或指定示例名称。"""

import argparse
import random
import time

import numpy as np

from astra.log import progress


def original():
    # Original demo | 原来的 100 帧随机耗时测试，约 30 秒
    for i in progress(range(100)):
        print(f"Processing image {i:03d}.fits")
        time.sleep(random.uniform(0.1, 0.5))


def files():
    # List + enumerate | 外层取索引，内层追踪有长度的列表
    names = ["A.fits", "B.fits", "C.fits"]
    for i, name in enumerate(progress(names), start=1):
        print(f"Frame {i}: {name}")
        time.sleep(0.15)


def lightcurve():
    # 1D array | 一次处理一个星等
    mags = np.array([15.0, 15.1, 15.3, 15.1, 15.0])
    for mag in progress(mags):
        flux = 10 ** (-0.4 * (mag - mags[0]))
        print(f"mag = {mag:.2f}, relative flux = {flux:.4f}")
        time.sleep(0.15)


def image():
    # 2D array | 同一张 3 行 4 列的模拟图像
    pixels = np.arange(12).reshape(3, 4)
    print(pixels)

    print("Rows | 按行 (3)")
    for row in progress(pixels):
        print(f"{row}  mean = {row.mean():.1f}")
        time.sleep(0.15)

    print("Columns | 按列 (4)")
    for column in progress(pixels.T):
        print(f"{column}  mean = {column.mean():.1f}")
        time.sleep(0.15)

    print("Pixels | 按像素 (12)")
    for value in progress(pixels.ravel()):
        print(f"Pixel = {value}")
        time.sleep(0.08)


def cube():
    # 3D array | 5 帧，每帧 3 行 4 列，按第一维遍历
    frames = np.arange(60).reshape(5, 3, 4)
    for i, frame in enumerate(progress(frames)):
        print(f"Frame {i}: shape = {frame.shape}, median = {np.median(frame)}")
        time.sleep(0.15)


def catalog():
    # Structured array | 按字段名读取模拟星表
    stars = np.array(
        [(101, 12.5), (102, 15.3), (103, 17.8)],
        dtype=[("id", "i4"), ("mag", "f8")],
    )
    for star in progress(stars):
        print(f"Star {star['id']}: mag = {star['mag']:.2f}")
        time.sleep(0.15)


def paired():
    # Paired arrays | 给 zip 指定总数，strict=True 检查两组观测数据是否等长
    times = np.array([0, 120, 240, 360])
    flux = np.array([1.00, 0.98, 0.99, 1.00])
    pairs = zip(times, flux, strict=True)
    for t, value in progress(pairs, total=len(times)):
        print(f"t = {t} s, flux = {value:.2f}")
        time.sleep(0.15)


def stream():
    # Generator | 每次只生成一帧模拟图像，无需提前构造整个数据立方体
    count = 5
    frames = (np.full((3, 4), i) for i in range(count))
    for frame in progress(frames, total=count):
        print(f"Frame mean = {frame.mean():.1f}")
        time.sleep(0.15)


def groups():
    # Dictionary + tuples | 按波段统计进度，每个波段包含多个文件
    bands = {"J": ("J1.fits", "J2.fits"), "W": ("W1.fits", "W2.fits")}
    for band, names in progress(bands.items()):
        print(f"{band}: {', '.join(names)}")
        time.sleep(0.25)


if __name__ == "__main__":
    examples = (files, lightcurve, image, cube, catalog, paired, stream, groups, original)
    demos = {f.__name__: f for f in examples}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("demo", nargs="?", default="quick", choices=["quick", "all", *demos])
    mode = parser.parse_args().demo
    for name, demo in demos.items():
        if mode in ("all", name) or (mode == "quick" and name != "original"):
            print(f"\n--- {name} ---")
            demo()  # Execute demo | 执行示例函数
