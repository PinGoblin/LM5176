"""End-to-end scenarios against the simulator.

Runs on CPython and MicroPython without any test framework:

    python3 tests/scenarios.py
    micropython tests/scenarios.py

The unittest suite runs the same scenarios through tests/test_scenarios.py.
"""

import sys
sys.path.insert(0, ".")
sys.path.insert(0, "tests")

import os  # noqa: E402
import time  # noqa: E402

from pingoblin_lm5176 import board as board_mod  # noqa: E402
from pingoblin_lm5176 import PowerBoard, DACNotFoundError, ConfigError, code_for_voltage  # noqa: E402
from pingoblin_lm5176.mock import MockI2C, MockPin  # noqa: E402

STATE = "lm5176_scenario_state.json"


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


CLOCK = Clock()


def _check(cond, msg):
    if not cond:
        raise AssertionError(msg)


def _remove_state():
    try:
        os.remove(STATE)
    except OSError:
        pass


def scenario_first_use():
    """New board: off, refuses to enable without a voltage, then runs at 12 V."""
    i2c, en = MockI2C(), MockPin()
    b = PowerBoard(i2c, en_pin=en, state_file=STATE)
    _check(not en.level, "starts off")
    try:
        b.enable()
        _check(False, "enable without a setpoint must raise")
    except ConfigError:
        pass
    b.enable(12.0)
    _check(en.level, "on after enable")
    _check(abs(i2c.output_voltage(en) - 12.0) < 0.005, "12 V")
    b.close()
    _check(not en.level, "off after close")


def scenario_restart_and_power_cycle():
    """The output channel comes back at its last voltage after a program restart and a power cycle."""
    i2c, en = MockI2C(), MockPin()
    b = PowerBoard(i2c, en_pin=en, state_file=STATE)
    b.enable(20.0)
    CLOCK.t += 30
    b.set_voltage(22.0)                    # inside the EEPROM interval: pending
    b.close()                              # stores it
    i2c.dac.power_on()
    en2 = MockPin()
    b2 = PowerBoard(i2c, en_pin=en2, state_file=STATE)
    _check(b2.restored and en2.level, "restored")
    _check(abs(i2c.output_voltage(en2) - 22.0) < 0.005, "at 22 V")
    b2.disable()
    b2.close()
    en3 = MockPin()
    b3 = PowerBoard(i2c, en_pin=en3, state_file=STATE)
    _check(not en3.level, "stays off after disable")
    b3.close()


def scenario_vlogic_unplugged():
    """VLOGIC lost: the output channel off, one exception, automatic recovery."""
    i2c, en = MockI2C(), MockPin()
    b = PowerBoard(i2c, en_pin=en, state_file=STATE)
    b.enable(15.0)
    i2c.dac.disconnect()
    raised = 0
    for _ in range(3):
        try:
            b.poll()
        except DACNotFoundError:
            raised += 1
    _check(raised == 1, "raised once, got %d" % raised)
    _check(not en.level, "held off")
    i2c.dac.reconnect()
    s = b.poll()
    _check(s.fault is None and en.level, "recovered")
    b.close()


def scenario_eeprom_rate_limit():
    """Many setpoint changes, few EEPROM writes."""
    i2c, en = MockI2C(), MockPin()
    b = PowerBoard(i2c, en_pin=en, state_file=None)
    b.enable(6.0)
    for i in range(240):                   # one change every 5 s for 20 minutes
        CLOCK.t += 5
        b.set_voltage(6.0 + (i % 24))
        b.poll()
    _check(i2c.dac.eeprom_writes <= 4, "EEPROM writes %d" % i2c.dac.eeprom_writes)
    b.close()
    _check(i2c.dac.eeprom_code == code_for_voltage(6.0 + (239 % 24)), "last setpoint stored")


def scenario_calibration():
    """Interactive 3-point calibration on a board 1.2 % high; kept after a restart; A2 at the top."""
    from pingoblin_lm5176.calibration import run
    i2c, en = MockI2C(error=lambda v: 1.012 * v - 0.15), MockPin()
    b = PowerBoard(i2c, en_pin=en, state_file=STATE)
    run(b, 3, read=lambda prompt: "y" if prompt.startswith("Only") else "%.3f" % i2c.output_voltage(en),
        write=lambda line: None, settle_s=0)
    b.enable(24.0)
    _check(abs(i2c.output_voltage(en) - 24.0) < 0.01, "24 V after calibration, got %.3f" % i2c.output_voltage(en))
    b.close()
    en2 = MockPin()
    b2 = PowerBoard(i2c, en_pin=en2, state_file=STATE)
    _check(b2.calibration is not None, "calibration restored")
    b2.set_voltage(12.0)
    _check(abs(i2c.output_voltage(en2) - 12.0) < 0.01, "12 V after restart")
    b2.close()
    low = lambda v: 0.985 * v - 0.25       # tops out at 29.94 V
    i3, en3 = MockI2C(error=low), MockPin()
    b3 = PowerBoard(i3, en_pin=en3, state_file=None, calibration=[(8.0, low(8.0)), (29.0, low(29.0))])
    try:
        b3.set_voltage(30.0)               # above this board's reach: runs at its highest voltage
    except RuntimeWarning:                 # raised instead of printed when warnings are errors
        pass
    b3.enable()
    _check(b3.fault_code == "A2" and en3.level, "A2, still on")
    b3.set_voltage(29.0)
    _check(b3.fault is None, "A2 cleared")
    b3.close()


def scenario_diagnose():
    """The diagnostic report runs and finds a conflict found by unplugging the board."""
    from pingoblin_lm5176.diagnose import run
    i2c = MockI2C()
    board = i2c.dac

    class Other:
        present = True

        def write(self, buf):
            pass

        def read(self, n):
            return bytes([0x11] * n)

    def read(prompt):
        i2c.devices[0x60] = Other() if prompt.startswith("Unplug") else board
        return ""
    # a real (short) sleep: with none, the simulated DAC records hundreds of thousands of writes
    # in 0.2 s, which exhausts the unix MicroPython heap
    rep = run(i2c, read=read, write=lambda line: None, duration_s=0.2, host_checks=False, sleep=time.sleep)
    _check(not rep.ok and "0x60" in rep.findings[0][0], "conflict found")
    _check(board.code == 4095, "DAC unchanged")


SCENARIOS = (scenario_first_use, scenario_restart_and_power_cycle, scenario_vlogic_unplugged,
             scenario_eeprom_rate_limit, scenario_calibration, scenario_diagnose)


def main():
    board_mod.now_s = CLOCK
    failed = 0
    for sc in SCENARIOS:
        _remove_state()
        try:
            sc()
            print("PASS", sc.__name__)
        except Exception as e:
            failed += 1
            print("FAIL", sc.__name__, repr(e))
    _remove_state()
    print("%d scenarios, %d failed" % (len(SCENARIOS), failed))
    return failed


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
