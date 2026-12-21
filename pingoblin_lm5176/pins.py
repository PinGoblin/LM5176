"""This module drives the enable pin (J3 pin 5), which switches the output channel on and off.

The enable pin is active high and has a 10 kΩ pull-down on the board, so the output channel is off whenever
the host does not drive it: before your program starts, after it exits, and while the
host is off.

[`PowerBoard`][pingoblin_lm5176.board.PowerBoard] accepts the enable pin in any of these forms:

| You pass | Platform | The library creates |
|---|---|---|
| An `int` | Raspberry Pi | `gpiozero.DigitalOutputDevice(pin)` (BCM numbering; gpiozero comes with Raspberry Pi OS) |
| An `int` | MicroPython | `machine.Pin(pin, Pin.OUT, value=0)` |
| An object with `on()` and `off()` | Any | Uses it as it is: `machine.Pin`, a gpiozero device, or [`MockPin`][pingoblin_lm5176.mock.MockPin] |
| `None` | Any | Nothing: the output channel cannot be switched on |
"""

from .bus import ConfigError
from ._compat import MICROPYTHON


class OutputPin:
    """A digital output that drives the enable pin, starting low.

    Args:
        pin: GPIO number, or an object with `on()` and `off()` methods.

    Raises:
        ConfigError: `pin` is not a GPIO number or a pin object, or gpiozero is missing
            on a Raspberry Pi.

    Attributes:
        level (bool): The level the pin is driven to.

    Example:
        ```python
        from pingoblin_lm5176 import OutputPin

        out = OutputPin(17)
        out.set(True)
        out.close()
        ```
    """

    def __init__(self, pin):
        self._owned = False
        if isinstance(pin, int) and not isinstance(pin, bool):
            self._dev = _make_gpio(pin)
            self._owned = True
        elif hasattr(pin, "on") and hasattr(pin, "off"):
            self._dev = pin
        else:
            raise ConfigError("en_pin must be a GPIO number or an object with on() and off(), not %r" % (pin,))
        self.pin = pin
        self.level = False
        self._dev.off()

    def set(self, value):
        """Drive the pin.

        Args:
            value: `True` for high (the output channel on), `False` for low.

        Example:
            ```python
            out.set(False)
            ```
        """
        if value:
            self._dev.on()
        else:
            self._dev.off()
        self.level = bool(value)

    def close(self):
        """Drive the pin low and release it if the library created it.

        After this the board's pull-down holds the enable pin low. Safe to call more than once.

        Example:
            ```python
            out.close()
            ```
        """
        if self._dev is None:
            return
        try:
            self._dev.off()
        finally:
            self.level = False
            if self._owned and hasattr(self._dev, "close"):
                self._dev.close()
            self._dev = None


def _make_gpio(pin):
    if MICROPYTHON:
        from machine import Pin
        return Pin(pin, Pin.OUT, value=0)
    try:
        from gpiozero import DigitalOutputDevice
    except ImportError:
        raise ConfigError("en_pin=%d needs gpiozero: install it with sudo apt install python3-gpiozero, "
                          "or pass a pin object with on() and off()" % pin)
    return DigitalOutputDevice(pin, initial_value=False)
