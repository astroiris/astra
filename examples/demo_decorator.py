"""Run with python examples/demo_decorator.py | 直接运行进度条装饰器示例。"""

from time import sleep

from astra.decorators import progress


@progress
def processing(files):
    # Original loop | 保留原函数的下标访问和循环写法
    if files:
        print(f"First frame: {files[0]}")

    for file in files:
        print(f"Processing {file}")
        sleep(0.3)

    return len(files)


if __name__ == "__main__":
    count = processing(["A.fits", "B.fits", "C.fits"])
    print(f"Processed {count} frames.")
