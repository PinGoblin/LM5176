# Specifications

PinGoblin 2 Channel DC to DC Converter.

| Parameter | Value |
|---|---|
| Input | 12 V or 24 V DC regulated adapter, 11.4–25.2 V. 24 V 10 A (240 W) recommended for full performance: see [Powering the board](power.md) |
| Input connector | 5.5 × 2.1 mm DC jack, centre positive, rated 10 A |
| Channel A output | 5.1 V nominal, 5.02–5.19 V worst case, 2 A continuous |
| Channel B output | 6.0–30.0 V set by the host, 5 A continuous at any setting (150 W at 30 V) |
| Channel B setpoint step | About 6.7 mV with 3.3 V logic, 10 mV with 5 V logic |
| Channel B setpoint accuracy | ±0.8 V at 6 V, ±0.6 V at 24 V (expected range, no load); ±0.06 V after [calibration](calibration.md) with 3 readings with a ±(0.1 % + 2 digit) meter. See [Channel B accuracy](accuracy.md) |
| Channel B current limit | 5.3–7.2 A |
| Channel B short-circuit protection | Automatic restart once the short is removed |
| Channel B switching frequency | 212 kHz nominal |
| Channel B default state | Off. On only while the host drives EN_B high |
| Input current at full load | Up to 7.8 A from a 24 V adapter (Channel B 5 A at 30 V, Channel A 2 A) |
| Standby input power | About 32 mW (Channel B off, no load) |
| Input protection | Reverse polarity protection (ideal diode), SMBJ24CA surge suppressor, 15 A very-fast fuse (not user-serviceable) |
| Output protection | Ideal diodes on both outputs (back-feed prevention) |
| Host interface | I²C and one GPIO (EN_B, active high) |
| I²C addresses | Setpoint DAC 0x60 and display 0x5A; 0x61 and 0x5B with the ADDR jumper bridged. The display answers only while Channel B is on |
| Display | Two digits, 0.28 in, red: the Channel B setting rounded to 1 V while Channel B is on. 0.5–5.0 mA per segment, set by the library (default 1.5 mA) |
| Boards per I²C bus | 2 |
| Logic supply (VLOGIC) | Equal to the host's logic voltage: 3.3 V (Raspberry Pi, Pico, ESP32) or 5 V (5 V Arduino). Range 3.0–5.5 V. Current up to 25 mA with Channel B on (display at the default brightness) |
| Compatible hosts | Raspberry Pi, Raspberry Pi Pico, ESP32, Arduino (5 V and 3.3 V), and other hosts with I²C |
| Connectors | DC jack (input), 5.08 mm screw terminal (Channel B, 18–12 AWG wire), 2.54 mm 5-pin header (host), 2.54 mm 2-pin header (Channel A) |
| Board size | 69 × 65.5 mm, 1.6 mm thick, 4-layer |
| Height | 14.1 mm above the board (J2 screw terminal); through-hole leads up to 2 mm below; 17.7 mm overall |
| Mounting | 4 × 2.7 mm holes for M2.5 screws, on a 62.0 × 58.5 mm rectangle, centres 3.5 mm from each edge. See [Mounting and enclosures](mounting.md) |
| Cooling | Free air. Allow airflow for extended running at maximum output |
