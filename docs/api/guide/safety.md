# Safety and limits

| Limit | Value | Enforced by |
|---|---|---|
| Channel B setpoint | 6.0–30.0 V nominal | Library: values outside the range raise [`ConfigError`][pingoblin_lm5176.bus.ConfigError] |
| Channel B current | 5 A continuous; limited to 5.3–7.2 A | Board: LM5176 current limit |
| VLOGIC | 3.0–3.6 V in this library (its hosts are 3.3 V); 3.0–5.5 V in the [Arduino library](arduino.md) | Library: a `vlogic` setting outside the range raises `ConfigError`. Connect VLOGIC to 3.3 V |
| DAC power-down modes | Not used | Library: a DAC found in a power-down mode is reset to normal mode before Channel B is enabled |
| EEPROM writes | At most one per 10 minutes, plus one on exit | Library |

**DAC power-down modes.** The MCP4725 power-down modes connect the DAC output to ground, which sets
Channel B to its highest voltage. The library does not use them, and switches Channel B off if the
DAC stops responding.

**I²C reset.** A reset call sent by other software on the I²C bus makes the DAC reload the voltage
stored in its EEPROM. `poll()` detects the change and restores the setpoint. The library does not
send reset calls.

**Short circuit.** While Channel B is shorted, the LM5176 stops and retries periodically. Normal
operation resumes once the short is removed.
