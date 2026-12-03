# Concepts

## Setpoint

The Channel B voltage is set by the MCP4725 DAC, which injects a current into the LM5176's feedback
pin. [`set_voltage()`][pingoblin_lm5176.board.PowerBoard.set_voltage] converts volts to a DAC code
using the nominal component values, writes it, and reads it back. It accepts 6.0 V to 30.0 V; anything
else raises [`ConfigError`][pingoblin_lm5176.bus.ConfigError] and changes nothing. Each DAC step is
about 6.7 mV.

The setpoint is nominal: the real voltage depends on part tolerances. See
[Setpoint accuracy](accuracy.md).

Set Channel B once, to the fans' rated voltage. The motor board controls fan speed.

## Switching Channel B

[`enable()`][pingoblin_lm5176.board.PowerBoard.enable] drives EN_B high after checking that the
DAC answers and holds a valid setpoint. [`disable()`][pingoblin_lm5176.board.PowerBoard.disable]
drives it low. The voltage can be changed while Channel B is on.

## Polling

Call [`poll()`][pingoblin_lm5176.board.PowerBoard.poll] every 1–5 s. It:

1. reads the DAC and rewrites the setpoint if the DAC has lost it;
2. switches Channel B off if the DAC stops responding, and back on when it responds again;
3. writes the setpoint to the DAC EEPROM when due.

It returns a [`Status`][pingoblin_lm5176.board.Status].

## Restore at start-up

When a program creates a [`PowerBoard`][pingoblin_lm5176.board.PowerBoard], Channel B is restored
at its last voltage if it was on when the previous program stopped:

| Event | Voltage restored from | On/off state restored from |
|---|---|---|
| Program restarted, board stayed powered | DAC register | State file on the host |
| Board power-cycled | DAC EEPROM, loaded at power-up | State file on the host |

The state file is `~/.local/state/pingoblin-lm5176/state.json` on Linux (`/root/...` when run as
root) and `/pingoblin_lm5176.json` on MicroPython. Pass `state_file=None` or `restore=False` to turn
this off. [`disable()`][pingoblin_lm5176.board.PowerBoard.disable] records "off", so Channel B stays
off at the next start.

Channel B is off between the program stopping and the next one starting, because EN_B is only
driven while a program runs.

## EEPROM writes

The DAC EEPROM lasts about 1 million writes. The library writes it the first time the setpoint
changes after start-up, then at most once every 10 minutes, and on
[`close()`][pingoblin_lm5176.board.PowerBoard.close] and program exit. At this rate, continuous setpoint
changes use fewer than 1 million writes in 19 years.

## Faults

Each fault raises an exception once, stating the cause and the corrective action. The fault clears
automatically in `poll()` once the cause is removed, so a program that catches the exception
continues to work.

| Fault | Exception | Cause | Channel B |
|---|---|---|---|
| `DAC_NOT_FOUND` | [`DACNotFoundError`][pingoblin_lm5176.bus.DACNotFoundError] | VLOGIC, SDA or SCL not connected | Switched off; restored automatically when the DAC responds |
| `DAC_STATE` | [`DACStateError`][pingoblin_lm5176.bus.DACStateError] | The DAC does not hold the setpoint and could not be rewritten | Switched off; restored automatically once the DAC holds the setpoint |
| `EEPROM_WRITE` | [`DACStateError`][pingoblin_lm5176.bus.DACStateError] | The setpoint could not be stored for the next power-up | Keeps running; retried every 10 minutes |

Channel B is switched off when the DAC is lost because, without VLOGIC, the DAC output is 0 V,
which sets Channel B to its highest voltage, about 30–31 V.
