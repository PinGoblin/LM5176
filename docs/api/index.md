# PinGoblin LM5176 Library

The `pingoblin_lm5176` library sets and switches Channel B of the PinGoblin LM5176 power board: the
6–30 V, 5 A supply for the motor board. The same code runs on a Raspberry Pi (Python 3.8 or later)
and on MicroPython boards such as the Raspberry Pi Pico and ESP32. It needs no third-party packages
apart from gpiozero on a Raspberry Pi, which Raspberry Pi OS includes.

The board has one chip on the I²C bus:

| Chip | Function | Address |
|---|---|---|
| MCP4725 | 12-bit DAC that sets the Channel B voltage, with EEPROM for the power-up value | 0x60 |

The LM5176 converter itself has no I²C connection. The host switches it on and off through EN_B
(J3 pin 6).

## Quick start

```python
import time
from pingoblin_lm5176 import PowerBoard

board = PowerBoard(en_pin=17)       # Raspberry Pi: I2C bus 1, EN_B on GPIO17
board.enable(24.0)                  # Channel B on at 24 V

while True:
    board.poll()                    # checks the DAC and recovers from faults
    time.sleep(2)
```

The library brings Channel B back on at its last voltage when your program starts again, so a
program that only calls `PowerBoard(en_pin=17)` and `poll()` keeps the motor board powered after a
restart.

## Where next

- [Installation](guide/install.md): Raspberry Pi OS or MicroPython.
- [Wiring](guide/wiring.md): The J3 header and which host pins to use.
- [Concepts](guide/concepts.md): Setpoint, enable, polling, restore at start-up and faults.
- [Running as a service](guide/service.md): Keep Channel B on whenever the Pi is running.
- [Setpoint accuracy](guide/accuracy.md): Worst-case Channel B voltage at each setpoint.
- [Safety and limits](guide/safety.md): What the library enforces and why.
- [MicroPython notes](guide/micropython.md)
- [Testing without hardware](guide/testing.md)
- [API reference](reference/board.md): Every class, method and property.
