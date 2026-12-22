# pingoblin_lm5176: library for the PinGoblin DC to DC Converters, for Python, MicroPython and Arduino

`pingoblin_lm5176` sets and switches the output channel of the PinGoblin 1 Channel and
2 Channel DC to DC Converters: the 6–30 V, 5 A
general-purpose supply for motors, motor driver boards, LED lighting and other DC loads, and keeps the
board's two-digit display showing the setting. The same code runs on a Raspberry Pi (Python 3.8 or
later) and on MicroPython boards such as the Raspberry Pi Pico and ESP32.

**Documentation:** <https://pingoblin.github.io/LM5176/>

| Board | User manual |
|---|---|
| PinGoblin 1 Channel DC to DC Converter | <https://pingoblin.github.io/LM5176/guide-1ch/> |
| PinGoblin 2 Channel DC to DC Converter | <https://pingoblin.github.io/LM5176/guide/> |

The files in `docs/` are the master copy. CI tests the library and publishes the site on every push
to `main`.

## Installation

### Raspberry Pi

```sh
sudo raspi-config        # Interface Options -> I2C
sudo pip install --break-system-packages git+https://github.com/PinGoblin/LM5176
```

### MicroPython

```sh
mpremote mip install github:PinGoblin/LM5176/micropython
```

### Arduino

Download `PinGoblin_LM5176-arduino.zip` from the
[installation page](https://pingoblin.github.io/LM5176/guide/installation/) and add it with
**Sketch → Include Library → Add .ZIP Library**. The library source is in `arduino/PinGoblin_LM5176`;
its desktop tests run with `make -C arduino/test`.

## Quick start

```python
import time
from pingoblin_lm5176 import PowerBoard

board = PowerBoard(en_pin=17)       # Raspberry Pi: I2C bus 1, enable pin (J3 pin 5) on GPIO17
board.enable(24.0)                  # Output channel on at 24 V
while True:
    board.poll()                    # checks the DAC, recovers from faults
    time.sleep(1)
```

## Examples

| Script | What it does |
|---|---|
| `examples/pi_basic.py` | Switches the output channel on for a few seconds and prints its status. |
| `examples/supply_service.py` | Keeps the output channel on and polls it: run as a service. |
| `examples/micropython_main.py` | The same on a Raspberry Pi Pico. |

The Raspberry Pi examples take `--mock` to run without hardware.

## Tests

```sh
pip install -r requirements-test.txt
python -m pytest                         # or: python -m unittest discover -s tests
micropython tests/scenarios.py
```

## Licence

MIT. See `LICENSE`.
