# Specifications

| Parameter | Value |
|---|---|
| Input | 12 V or 24 V DC regulated adapter, 11.4–25.2 V. 24 V 10 A (240 W) recommended for full performance: see [Powering the board](power.md) |
| Input connector | 5.5 × 2.1 mm DC jack, centre positive, rated 10 A |
| Channel A output | 5.1 V nominal, 5.02–5.19 V worst case, 2 A continuous |
| Channel B output | 6.0–30.0 V set by the host, 5 A continuous at any setting (150 W at 30 V) |
| Channel B setpoint step | About 6.7 mV |
| Channel B setpoint accuracy | ± 0.9 V worst case across all part tolerances (see [Setpoint accuracy](../api/guide/accuracy.md)) |
| Channel B current limit | 5.3–7.2 A |
| Channel B short circuit | Converter stops and retries automatically (hiccup mode) |
| Channel B switching frequency | About 212 kHz, with spread-spectrum dithering |
| Channel B default state | Off. On only while the host drives EN_B high |
| Input current at full load | Up to 7.8 A from a 24 V adapter (Channel B 5 A at the 30 V setting's worst-case 30.8 V, Channel A 2 A, 22.8 V supply, estimated efficiency) |
| Standby input power | About 32 mW (Channel B off, no load) |
| Input protection | Reverse polarity protection (ideal diode), SMBJ24CA surge suppressor, 15 A very-fast fuse (not user-serviceable) |
| Output protection | Ideal diodes on both outputs (back-feed prevention) |
| Host interface | I²C (MCP4725 DAC at address 0x60) and one GPIO (EN_B, active high) |
| Logic supply (VLOGIC) | 3.3 V from the host (3.0–3.6 V) |
| Compatible hosts | Raspberry Pi, Raspberry Pi Pico, ESP32, and other 3.3 V hosts with I²C |
| Connectors | DC jack (input), XT30 socket (Channel B), 2.54 mm 6-pin header (host) |
| Board size | 83 × 60.5 mm, 4-layer |
| Mounting | 4 × 2.7 mm holes for M2.5 screws, on a 76.0 × 53.5 mm rectangle, centres 3.5 mm from each edge |

Continuous ratings and temperatures are final after prototype bench testing.
