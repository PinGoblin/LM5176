# Safety and limits

| Limit | Value | Enforced by |
|---|---|---|
| Output setpoint | 6.0–30.0 V nominal | Library: values outside the range raise [`ConfigError`][pingoblin_lm5176.bus.ConfigError] (Python) or return `false` with `LM5176_CONFIG` (Arduino), and change nothing |
| Output current | 5 A continuous; limited to 5.3–7.2 A | Board: LM5176 current limit |
| VLOGIC | Python and MicroPython: 3.0–3.6 V (their hosts are 3.3 V). Arduino: 3.0–5.5 V, or 3.0–3.6 V on 3.3 V-only boards | Library: a `vlogic` setting outside the range is refused. Connect VLOGIC to the host's logic supply |
| DAC power-down modes | Not used | Library: a DAC found in a power-down mode is reset to normal mode before the output channel is enabled |
| EEPROM writes | At most one per 10 minutes, plus one at program exit (Python) or on `save()` | Library |

**DAC power-down modes.** The MCP4725 power-down modes connect the DAC output to ground, which sets
the output channel to its highest voltage. The libraries do not use them, and switch the output channel off if the
DAC stops responding.

**I²C reset.** A reset call sent by other software on the I²C bus makes the DAC reload the voltage
stored in its EEPROM. `poll()` detects the change and restores the setpoint. The libraries do not
send reset calls.

**Short circuit.** While the output channel is shorted, the LM5176 stops and retries periodically. Normal
operation resumes once the short is removed.
