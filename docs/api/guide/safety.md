# Safety and limits

| Limit | Value | Enforced by |
|---|---|---|
| Channel B setpoint | 6.0–30.0 V nominal | Library: [`ConfigError`][pingoblin_lm5176.bus.ConfigError] outside it |
| Channel B current | 5 A continuous; limited to 5.3–7.2 A | Board (LM5176 current limit) |
| VLOGIC | 3.0–3.6 V | Library: `vlogic` outside it raises `ConfigError`. Wire VLOGIC to 3.3 V |
| DAC power-down modes | Never used | Library: every write sends normal mode; a DAC found powered down is reset, and Channel B is never enabled while it is |
| EEPROM writes | At most one per 10 minutes, plus on exit | Library |

**Why the library never uses the DAC power-down modes:** they pull the DAC output to ground, which
sets Channel B to its highest voltage. For the same reason Channel B is switched off whenever the
DAC stops answering.

**I²C general calls:** the library never sends them. Other software on the same bus that sends a
general-call reset makes the DAC reload its EEPROM value; `poll()` notices and rewrites the
setpoint.

**Short circuit:** a short on Channel B makes the LM5176 stop and retry by itself (hiccup mode).
Remove the short and Channel B recovers without any action from the library.
