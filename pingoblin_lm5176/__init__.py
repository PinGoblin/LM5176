"""PinGoblin 1 Channel and 2 Channel DC to DC Converters: Python and MicroPython library.

The package re-exports everything most programs need, so `from pingoblin_lm5176 import
PowerBoard` is enough for normal use.

Example: Raspberry Pi
    ```python
    from pingoblin_lm5176 import PowerBoard

    board = PowerBoard(en_pin=17)           # I2C bus 1, enable pin (J3 pin 5) on GPIO17
    board.enable(12.0)                      # Output channel on at 12 V
    ```

Example: MicroPython
    ```python
    from machine import I2C, Pin
    from pingoblin_lm5176 import PowerBoard

    board = PowerBoard(I2C(0, sda=Pin(4), scl=Pin(5), freq=400000), en_pin=6)
    board.enable(12.0)
    ```
"""

from .board import (PowerBoard, Status, voltage_for_code, code_for_voltage, default_state_file,
                    V_MIN, V_MAX, VREF, R_UP, R_DOWN, R_INJ, VLOGIC_RANGE, EEPROM_INTERVAL_S, CURRENT_LIMIT,
                    FAULT_CODES)
from .mcp4725 import MCP4725, DacStatus
from .display import Display
from .calibration import Calibration, CalibrationError
from .pins import OutputPin
from .bus import (LM5176Error, ConfigError, BusError, DACNotFoundError, DACStateError, NotSupported,
                  LinuxI2C, open_bus)

__version__ = "0.1.0"
