# Testing without hardware

The library includes a simulator, so you can develop and test on any computer.
[`MockI2C`][pingoblin_lm5176.mock.MockI2C] holds a simulated MCP4725 that behaves like the real
chip on the bus, and [`MockPin`][pingoblin_lm5176.mock.MockPin] stands in for the enable pin.

```python
from pingoblin_lm5176 import PowerBoard, DACNotFoundError
from pingoblin_lm5176.mock import MockI2C, MockPin

i2c, en = MockI2C(), MockPin()
board = PowerBoard(i2c, en_pin=en, state_file=None)
board.enable(24.0)
print("%.2f V" % i2c.output_voltage(en))      # 24.00 V

i2c.dac.disconnect()                     # simulate VLOGIC unplugged
try:
    board.poll()
except DACNotFoundError as e:
    print(e)                             # Output channel switched off
i2c.dac.reconnect()
print(board.poll().output_on)            # True: recovered automatically
```

The example scripts take `--mock`:

```sh
python3 examples/supply_service.py --mock
```
