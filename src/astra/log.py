from datetime import datetime, timedelta
from numbers import Integral
from time import perf_counter

from rich import print as rprint
from rich.progress import BarColumn, Progress, TaskProgressColumn, TextColumn

_TIME_FORMAT = "%m-%d %H:%M:%S"
_UNKNOWN_ETA = "-- -- --:--:--"


def _format_duration(seconds):
    """
    Format elapsed time.
    将运行秒数转换为统一的时间格式。
    """

    seconds = round(seconds)

    # Convert seconds into days, hours and minutes
    # 将秒数依次转换为天、小时和分钟
    days, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)

    duration = f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    if days > 0:
        return f"{days}d {duration}"

    return duration


def _get_total(items, total):
    """Get the expected count without reading items | 不消耗迭代器就获取任务总数。"""
    if total is None:
        try:
            return len(items)
        except TypeError:
            raise TypeError(
                "Items have no length. Use progress(items, total=...)."
            ) from None

    if isinstance(total, bool) or not isinstance(total, Integral):
        raise TypeError("total must be an integer")
    if total < 0:
        raise ValueError("total must be non-negative")
    return int(total)


def _format_eta(now, elapsed, done, total):
    """Estimate finish time from the mean duration | 根据平均耗时估算结束时间。"""
    average = elapsed / done
    try:
        end = now + timedelta(seconds=average * (total - done))
    except OverflowError:
        # A distant ETA must not interrupt processing | 日期超出表示范围时继续处理
        return _UNKNOWN_ETA
    return end.strftime(_TIME_FORMAT)


def progress(items, *, total=None):
    """
    Track iteration progress. Supply total for iterators without len().
    按原顺序逐项返回数据。生成器、zip 等没有长度的对象需传入 total。
    total 只用于估算进度，不限制迭代次数。
    """

    total = _get_total(items, total)
    done = 0

    # Progress layout | 进度条显示布局
    with Progress(
        TextColumn("{task.description}"),
        BarColumn(bar_width=None),
        TaskProgressColumn(),
        TextColumn("{task.completed}/{task.total}"),
        TextColumn("{task.fields[eta]}"),
        disable=total == 0,
    ) as bar:

        # Start time | 记录开始时间
        start = datetime.now()
        clock = perf_counter()

        # Create task | 创建任务
        task = bar.add_task(start.strftime(_TIME_FORMAT), total=total, eta=_UNKNOWN_ETA)

        for done, item in enumerate(items, start=1):
            # Hide the stale percentage before the first extra item.
            # 发现额外数据时立即隐藏失效的百分比，继续处理每一项。
            if done == total + 1 and total:
                bar.update(task, visible=False, refresh=True)

            yield item

            # Update after processing | 外层循环处理完当前项后再计入进度
            if done <= total:
                elapsed = perf_counter() - clock
                eta = _format_eta(datetime.now(), elapsed, done, total)
                bar.update(task, completed=done, eta=eta)

    # Report only after normal exhaustion | 仅在正常遍历结束后汇总
    if done != total:
        status = f"[yellow]Expected {total} items, processed {done}.[/yellow]"
    elif done:
        status = "[bold green]✓ Process done.[/bold green]"
    else:
        return

    duration = _format_duration(perf_counter() - clock)
    rprint(f"{status} Total elapsed time: [cyan]{duration}[/cyan]")
