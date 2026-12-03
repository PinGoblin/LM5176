# Connectors

## J1: Power input

5.5 × 2.1 mm DC jack, centre positive, rated 10 A, for a 12 V or 24 V adapter. See [Powering the board](power.md).

## J2: Channel B output

XT30 socket. Connect it to the motor board's XT30 input with an XT30 lead.

| Contact | Signal |
|---|---|
| + | Channel B, 6–30 V |
| − | GND |

## J3: Host header

6-pin, 2.54 mm pitch.

| J3 pin | Signal | Connection | Raspberry Pi | Pico | ESP32 DevKit |
|---|---|---|---|---|---|
| 1 | 5V | (Optional) Channel A out, to power the host | 5V (pin 2) | VSYS | 5V |
| 2 | GND | **(Required)** | GND (pin 6) | GND | GND |
| 3 | VLOGIC | **(Required)** 3.3 V from the host: powers the DAC and I²C pull-ups | 3V3 (pin 1) | 3V3(OUT) | 3V3 |
| 4 | SDA | **(Required)** I²C data | GPIO2 (pin 3) | GP4 | GPIO21 |
| 5 | SCL | **(Required)** I²C clock | GPIO3 (pin 5) | GP5 | GPIO22 |
| 6 | EN_B | **(Required)** High switches Channel B on | GPIO17 (pin 11) | GP6 | GPIO25 |

EN_B can use any free GPIO; the table shows the one the examples use. It has a 10 kΩ pull-down on
the board, so Channel B stays off until your program drives it high.

The board has 10 kΩ I²C pull-ups to VLOGIC. The MCP4725 DAC is at address **0x60**: make sure no
other device on the same I²C bus uses it.
