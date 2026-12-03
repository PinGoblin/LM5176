# MicroPython notes

- Create `machine.I2C` yourself and pass it to [`PowerBoard`][pingoblin_lm5176.board.PowerBoard]:
  [`open_bus()`][pingoblin_lm5176.bus.open_bus] only works on Linux.
- Pass the EN_B GPIO as a number (`en_pin=6`) or a `machine.Pin`.
- The state file is `/pingoblin_lm5176.json` in flash. It is written only when Channel B is switched
  on or off, not on every poll.
- There is no automatic save at exit on MicroPython. Call
  [`close()`][pingoblin_lm5176.board.PowerBoard.close] before a planned stop, or rely on the
  10-minute EEPROM write.
- `poll()` is quick (one 5-byte I²C read) and can run from a timer or an `asyncio` task.
- CI runs the end-to-end scenarios under MicroPython (`tests/scenarios.py`) and compiles the
  library to `.mpy` files on every push.

Example `main.py` for a Pico, in `examples/micropython_main.py`:

```python
import time
from machine import I2C, Pin
from pingoblin_lm5176 import PowerBoard, LM5176Error

board = PowerBoard(I2C(0, sda=Pin(4), scl=Pin(5), freq=400000), en_pin=6)
if not board.enabled:
    board.enable(24.0)

while True:
    try:
        board.poll()
    except LM5176Error as e:
        print("Fault:", e)
    time.sleep(2)
```
