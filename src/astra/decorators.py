"""Function decorators | 函数装饰器。"""

from functools import wraps
from inspect import Parameter, signature

from .log import progress as _track


class _TrackedIterable:
    """Track direct iteration, keeping common sequence operations available.
    直接遍历时显示进度，长度、下标和属性访问交给原始数据。
    """

    def __init__(self, items, total):
        self._items = items
        self._total = total

    def __iter__(self):
        return _track(self._items, total=self._total)

    def __bool__(self):
        return bool(self._items)

    def __len__(self):
        return len(self._items)

    def __getitem__(self, key):
        return self._items[key]

    def __setitem__(self, key, value):
        self._items[key] = value

    def __getattr__(self, name):
        return getattr(self._items, name)


def progress(func=None, *, target=None, total=None):
    """Track a loop over a function argument without changing the loop body.

    @progress 默认追踪第一个参数，跳过 self 和 cls。
    @progress(target="files") 按参数名指定数据源。生成器需提供 total。
    """

    def decorate(function):
        sig = signature(function)
        # Bind by name | 定义时选定参数，兼容位置调用和关键字调用
        name = target
        if name is None:
            name = next((n for n in sig.parameters if n not in ("self", "cls")), None)
        if name is None:
            raise ValueError("@progress needs a function with an iterable parameter")
        if name not in sig.parameters:
            raise ValueError(f"Unknown progress target {name!r} in {function.__name__}{sig}")
        if sig.parameters[name].kind in (Parameter.VAR_POSITIONAL, Parameter.VAR_KEYWORD):
            raise ValueError("The progress target must be a named parameter")

        @wraps(function)
        def wrapper(*args, **kwargs):
            bound = sig.bind(*args, **kwargs)
            bound.apply_defaults()
            items = bound.arguments[name]
            if items is None:
                return function(*args, **kwargs)

            # Wrap only the selected input | 仅包装本次调用中需要追踪的数据
            tracked = _TrackedIterable(items, total)
            bound.arguments[name] = tracked
            result = function(*bound.args, **bound.kwargs)
            return items if result is tracked else result

        return wrapper

    return decorate if func is None else decorate(func)
