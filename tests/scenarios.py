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
    _check(abs(i2c.channel_b(en) - 12.0) < 0.005, "12 V")
    b.close()
    _check(not en.level, "off after close")


def scenario_restart_and_power_cycle():
    """Channel B comes back at its last voltage after a program restart and a power cycle."""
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
    _check(abs(i2c.channel_b(en2) - 22.0) < 0.005, "at 22 V")
    b2.disable()
    b2.close()
    en3 = MockPin()
    b3 = PowerBoard(i2c, en_pin=en3, state_file=STATE)
    _check(not en3.level, "stays off after disable")
    b3.close()


def scenario_vlogic_unplugged():
    """VLOGIC lost: Channel B off, one exception, automatic recovery."""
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


SCENARIOS = (scenario_first_use, scenario_restart_and_power_cycle, scenario_vlogic_unplugged,
             scenario_eeprom_rate_limit)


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
