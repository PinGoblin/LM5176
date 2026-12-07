"""Portability layer so the same code runs on MicroPython and CPython.

Internal module: not part of the public interface.
"""

import sys
import time

MICROPYTHON = sys.implementation.name == "micropython"

if hasattr(time, "ticks_ms"):
    def ticks_ms():
        return time.ticks_ms()

    def ticks_diff(a, b):
        return time.ticks_diff(a, b)

    def sleep_ms(ms):
        time.sleep_ms(ms)
else:
    def ticks_ms():
        return int(time.monotonic() * 1000)

    def ticks_diff(a, b):
        return a - b

    def sleep_ms(ms):
        time.sleep(ms / 1000.0)


def now_s():
    """Monotonic time.

    Returns:
        Seconds from an arbitrary start point, as a float. Only differences are meaningful.
    """
    return ticks_ms() / 1000.0


def clamp(v, lo, hi):
    """Limit a value to a range.

    Args:
        v: Value to limit.
        lo: Lowest allowed value.
        hi: Highest allowed value.

    Returns:
        `v`, or the nearer limit if `v` is outside `lo`..`hi`.
    """
    return lo if v < lo else hi if v > hi else v


def warn(message):
    """Report a non-fatal problem once: `warnings.warn` on CPython, a printed line on MicroPython."""
    try:
        import warnings
        warnings.warn(message, RuntimeWarning, stacklevel=3)
    except ImportError:
        print("Warning:", message)
