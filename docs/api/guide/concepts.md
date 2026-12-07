# Programming concepts

Both libraries work the same way. The examples show Python first and Arduino second; MicroPython
uses the Python code with an I²C object (see [MicroPython notes](micropython.md)).

| Task | Python and MicroPython | Arduino |
|---|---|---|
| Create | `board = PowerBoard(en_pin=17)` | `LM5176PowerBoard board(7, 5.0);` then `board.begin();` |
| Set the voltage | `board.set_voltage(24.0)` | `board.setVoltage(24.0);` |
| Switch on | `board.enable()` or `board.enable(24.0)` | `board.enable();` or `board.enable(24.0);` |
| Switch off | `board.disable()` | `board.disable();` |
| Check and recover | `board.poll()` | `board.poll();` |
| Store the voltage now | `board.save()` | `board.save();` |
| Read the setpoint | `board.setpoint` | `board.setpoint()` |
| Active fault | `board.fault` | `board.fault()` |
| Fault code (`E1`, `A1` …) | `board.fault_code` | `board.faultCode()` |
| Display brightness | `PowerBoard(..., display_brightness=1.5)` | `board.setDisplayBrightness(1.5);` |
| Display answering | `board.display_ok` | `board.displayOk()` |
| Release at exit | `board.close()` | Not needed |

## Setpoint

The Channel B voltage is set by the MCP4725 DAC, which injects a current into the LM5176's feedback
pin. The library converts volts to a DAC code using the nominal component values, writes it and
reads it back. It accepts 6.0 V to 30.0 V; anything else is refused and changes nothing. Each DAC
step is about 6.7 mV with 3.3 V logic and 10 mV with 5 V logic.

The DAC is powered from VLOGIC, so the setpoint scales with it: tell the library the voltage on
VLOGIC (`vlogic`, default 3.3 V in Python; the second constructor argument in Arduino). The setpoint
is nominal: the real voltage also depends on part tolerances. See [Channel B accuracy](../../guide/accuracy.md).

Set Channel B to the voltage your load needs. It can be changed at any time, with Channel B on or off.

=== "Python"

    ```python
    board.set_voltage(24.0)          # returns the nominal voltage set, 23.999 V
    ```

=== "Arduino"

    ```cpp
    if (!board.setVoltage(24.0)) Serial.println(board.lastErrorMessage());
    ```

## Switching Channel B

`enable()` drives EN_B high after checking that the DAC answers and holds a setpoint between 6 V
and 30 V. `disable()` drives it low. The voltage can be changed while Channel B is on.

A new board has no stored setpoint: pass a voltage to the first `enable()`, or call `set_voltage()`
(`setVoltage()`) first.

## Setpoint display

The libraries keep the board's two-digit display showing the setpoint, rounded to the nearest volt,
whenever Channel B is on; your program needs no display code. The display driver is held in reset
while EN_B is low, so the display is dark whenever Channel B is off, including when the program
stops. Each time Channel B is switched on, the library sets the driver up again and shows the
setpoint, and it updates the display on every change of setpoint.

A display that stops answering never affects Channel B: `display_ok` (`displayOk()`) becomes
false, and `poll()` sets the display up again when it answers. A board without a display works
the same way.

Brightness is 0.5–5.0 mA per segment (default 1.5 mA). The display draws its current from VLOGIC:
up to 22 mA at the default with `88` shown.

## Polling

Call `poll()` about once a second. It:

1. reads the DAC and rewrites the setpoint if the DAC has lost it;
2. switches Channel B off if the DAC stops responding, and back on when it responds again;
3. updates the display: alternates a non-fatal fault code with the setpoint, one second each, and
   sets the display up again if it stopped answering;
4. writes the setpoint to the DAC EEPROM when due.

Python returns a [`Status`][pingoblin_lm5176.board.Status]; Arduino returns the active fault.

## Start-up

The DAC loads its stored setpoint from EEPROM at power-up, so Channel B always comes back at its
last stored voltage. Whether it comes back **on** depends on the host:

| Host | At start-up |
|---|---|
| Raspberry Pi, MicroPython | Creating a [`PowerBoard`][pingoblin_lm5176.board.PowerBoard] switches Channel B back on if it was on when the previous program stopped. The on/off state is kept in a file, one per board address: `~/.local/state/pingoblin-lm5176/state.json` on Linux (`/root/...` when run as root; `state-0x61.json` for a board at 0x61), `/pingoblin_lm5176.json` on MicroPython (`/pingoblin_lm5176-0x61.json` for 0x61). Pass `state_file=None` or `restore=False` to turn this off. `disable()` records "off" |
| Arduino | The sketch runs from `setup()` after every power-up and reset, so it calls `enable()` itself |

Channel B is off while no program is running, because EN_B is only driven by a running program and
has a pull-down on the board.

## EEPROM writes

The DAC EEPROM lasts about 1 million writes. The libraries write it the first time the setpoint
changes after start-up, then at most once every 10 minutes, and when `save()` is called (and, in
Python, at `close()` and program exit). At this rate, continuous setpoint changes use fewer than
1 million writes in 19 years.

## Faults

Each fault is reported once, stating the cause and the corrective action: Python raises an
exception, and Arduino prints the message to the stream set with `setErrorStream()`. The fault
clears automatically in `poll()` once the cause is removed, so the program continues to work
without recovery code.

| Code | Fault | Python exception | Arduino value | Cause | Channel B |
|---|---|---|---|---|---|
| `E1` | `DAC_NOT_FOUND` | [`DACNotFoundError`][pingoblin_lm5176.bus.DACNotFoundError] | `LM5176_DAC_NOT_FOUND` | VLOGIC, SDA or SCL not connected | Switched off; restored automatically when the DAC responds |
| `E2` | `DAC_STATE` | [`DACStateError`][pingoblin_lm5176.bus.DACStateError] | `LM5176_DAC_STATE` | The DAC does not hold the setpoint and could not be rewritten | Switched off; restored automatically once the DAC holds the setpoint |
| `A1` | `EEPROM_WRITE` | [`DACStateError`][pingoblin_lm5176.bus.DACStateError] | `LM5176_EEPROM_WRITE` | The setpoint could not be stored for the next power-up | Keeps running; retried every 10 minutes |
| — | Configuration | [`ConfigError`][pingoblin_lm5176.bus.ConfigError] | `LM5176_CONFIG` | A setpoint outside 6–30 V, a `vlogic` outside its range, a display brightness outside 0.5–5.0 mA, no EN_B pin, or no setpoint on a new board | Unchanged |

Codes are a letter and a digit. Codes starting with **E** switch Channel B off; the display is then
dark, because it is switched off with Channel B. Codes starting with **A** leave Channel B running,
and the display alternates the code with the setpoint, one second each. Several **A** faults are
shown in turn, each followed by the setpoint. See [Fault codes](../../guide/leds.md#fault-codes) in
the user guide.

Channel B is switched off when the DAC is lost because, without VLOGIC, the DAC output is 0 V,
which sets Channel B to its highest voltage, about 30–31 V.
