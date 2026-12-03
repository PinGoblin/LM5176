# Testing without hardware

The library includes a simulator, so you can develop and test on any computer.
[`MockI2C`][pingoblin_lm5176.mock.MockI2C] holds a simulated MCP4725 that behaves like the real
chip on the bus, and [`MockPin`][pingoblin_lm5176.mock.MockPin] stands in for EN_B.

```python
from pingoblin_lm5176 import PowerBoard, DACNotFoundError
from pingoblin_lm5176.mock import MockI2C, MockPin

i2c, en = MockI2C(), MockPin()
board = PowerBoard(i2c, en_pin=en, state_file=None)
board.enable(24.0)
print("%.2f V" % i2c.channel_b(en))      # 24.00 V

i2c.dac.disconnect()                     # simulate VLOGIC unplugged
try:
    board.poll()
except DACNotFoundError as e:
    print(e)                             # Channel B switched off
i2c.dac.reconnect()
print(board.poll().output_on)            # True: recovered by itself
```

The example scripts take `--mock`:

```sh
python3 examples/supply_service.py --mock
```

## The library's own tests

```sh
pip install -r requirements-test.txt     # pytest and coverage
python -m pytest
python -m unittest discover -s tests     # standard library only
micropython tests/scenarios.py           # end-to-end scenarios under MicroPython
```

Every example in the API reference is run by the test suite, and the output shown in its comments
is checked.
