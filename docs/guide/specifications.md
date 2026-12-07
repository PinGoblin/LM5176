# Specifications

| Parameter | Value |
|---|---|
| Input | 12 V or 24 V DC regulated adapter, 11.4–25.2 V. 24 V 10 A (240 W) recommended for full performance: see [Powering the board](power.md) |
| Input connector | 5.5 × 2.1 mm DC jack, centre positive, rated 10 A |
| Channel A output | 5.1 V nominal, 5.02–5.19 V worst case, 2 A continuous |
| Channel B output | 6.0–30.0 V set by the host, 5 A continuous at any setting (150 W at 30 V) |
| Channel B setpoint step | About 6.7 mV with 3.3 V logic, 10 mV with 5 V logic |
| Channel B setpoint accuracy | ±0.9 V worst case across all part tolerances (see [Setpoint accuracy](../api/guide/accuracy.md)) |
| Channel B current limit | 5.3–7.2 A |
| Channel B short-circuit protection | Automatic restart once the short is removed |
| Channel B switching frequency | 212 kHz nominal |
| Channel B default state | Off. On only while the host drives EN_B high |
| Input current at full load | Up to 7.8 A from a 24 V adapter (Channel B 5 A at 30 V, Channel A 2 A) |
| Standby input power | About 32 mW (Channel B off, no load) |
| Input protection | Reverse polarity protection (ideal diode), SMBJ24CA surge suppressor, 15 A very-fast fuse (not user-serviceable) |
| Output protection | Ideal diodes on both outputs (back-feed prevention) |
| Host interface | I²C (MCP4725 DAC at address 0x60, or 0x61 with the ADDR jumper bridged) and one GPIO (EN_B, active high) |
| Boards per I²C bus | 2 |
| Logic supply (VLOGIC) | Equal to the host's logic voltage: 3.3 V (Raspberry Pi, Pico, ESP32) or 5 V (5 V Arduino). Range 3.0–5.5 V |
| Compatible hosts | Raspberry Pi, Raspberry Pi Pico, ESP32, Arduino (5 V and 3.3 V), and other hosts with I²C |
| Connectors | DC jack (input), XT30 socket (Channel B), 2.54 mm 5-pin header (host), 2.54 mm 2-pin header (Channel A) |
| Board size | 83 × 60.5 mm, 4-layer |
| Mounting | 4 × 2.7 mm holes for M2.5 screws, on a 76.0 × 53.5 mm rectangle, centres 3.5 mm from each edge |
