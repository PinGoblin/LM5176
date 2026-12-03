# pingoblin_lm5176: PinGoblin LM5176 power board library for Python and MicroPython

`pingoblin_lm5176` sets and switches Channel B of the PinGoblin LM5176 power board: the 6–30 V, 5 A
supply for the motor board. The same code runs on a Raspberry Pi (Python 3.8 or later) and on
MicroPython boards such as the Raspberry Pi Pico and ESP32.

**Documentation:** <https://pingoblin.github.io/LM5176/>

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

## Quick start

```python
import time
from pingoblin_lm5176 import PowerBoard

board = PowerBoard(en_pin=17)       # Raspberry Pi: I2C bus 1, EN_B (J3 pin 6) on GPIO17
board.enable(24.0)                  # Channel B on at 24 V
while True:
    board.poll()                    # checks the DAC, recovers from faults
    time.sleep(2)
```

## Examples

| Script | What it does |
|---|---|
| `examples/pi_basic.py` | Switches Channel B on for a few seconds and prints its status. |
| `examples/supply_service.py` | Keeps Channel B on and polls it: run as a service. |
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
