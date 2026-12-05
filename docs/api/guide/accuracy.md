# Setpoint accuracy

The library converts volts to a DAC code with nominal part values. The real Channel B voltage
differs because of the LM5176 reference (0.788–0.812 V) and the 1 % feedback resistors. The table
shows the lowest and highest output across every combination of those tolerances.

| Setpoint (V) | DAC code | Nominal (V) | Lowest (V) | Highest (V) | Shift per 1 % VLOGIC error (V) |
|---|---|---|---|---|---|
| 6.0 | 3622 | 6.006 | 5.11 | 6.93 | 0.24 |
| 9.0 | 3176 | 9.001 | 8.10 | 9.92 | 0.21 |
| 12.0 | 2729 | 12.002 | 11.10 | 12.93 | 0.18 |
| 15.0 | 2282 | 15.003 | 14.10 | 15.93 | 0.15 |
| 18.0 | 1836 | 17.997 | 17.10 | 18.92 | 0.12 |
| 24.0 | 942 | 23.999 | 23.09 | 24.93 | 0.06 |
| 27.0 | 495 | 27.000 | 26.04 | 27.99 | 0.03 |
| 30.0 | 49 | 29.995 | 28.97 | 31.05 | 0.00 |

Not included:

- **VLOGIC.** The DAC runs from the host's 3.3 V, so its accuracy scales the DAC voltage. The last
  column shows the effect of a 1 % error; it is largest at low setpoints. If you have measured your
  host's 3.3 V pin, pass it as `PowerBoard(vlogic=...)`. The shift depends only on the DAC voltage,
  so the column applies to 5 V hosts too: see [Arduino](arduino.md) for USB and J4 supply ranges.
- **The MCP4725 DAC's own offset and gain error.**
- **The output ideal diode** (U5), which drops a further few tens of millivolts at full load.

If your load needs at least 6 V, set Channel B to 7 V or more.
