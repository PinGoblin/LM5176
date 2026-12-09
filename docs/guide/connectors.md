# Connectors

## J1 and J2 pinout

![J1 DC input polarity and J2 Channel B output polarity](../images/pinout-power.png){ width="620" }

## J1: Power input

5.5 × 2.1 mm DC jack, centre positive, rated 10 A, for a 12 V or 24 V adapter. The plug enters from
the top edge of the board. See [Powering the board](power.md).

## J2: Channel B output

5.08 mm screw terminal, 6–30 V at 5 A. The wires enter from the right-hand edge of the board.

- **Wire:** 18 AWG (0.75 mm²) minimum; the terminal takes up to 12 AWG (2.5 mm²). Strip about
  6 mm and tighten the screw firmly.
- **Another PinGoblin board:** connect J2 to that board's screw-terminal power input (for example
  J2 VIN on the DRV8874 motor board), "+" to "+" and "−" to "−".

| Contact | Signal |
|---|---|
| + | Channel B, 6–30 V |
| − | GND |

## J3 and J4 pinout

![Pinout of J3 (host connection) and J4 (Channel A 5 V output)](../images/pinout-headers.png){ width="620" }

## J3: Host header

5-pin, 2.54 mm pitch. Pin 1 (square pad) is the pin nearest the bottom edge of the board.

| J3 pin | Signal | Connection | Raspberry Pi | Pico | ESP32 DevKit | Arduino Uno / Nano |
|---|---|---|---|---|---|---|
| 1 | GND | **(Required)** | GND (pin 6) | GND | GND | GND |
| 2 | VLOGIC | **(Required)** The host's logic supply, 3.3 V or 5 V: powers the DAC and I²C pull-ups | 3V3 (pin 1) | 3V3(OUT) | 3V3 | 5V |
| 3 | SDA | **(Required)** I²C data | GPIO2 (pin 3) | GP4 | GPIO21 | A4 |
| 4 | SCL | **(Required)** I²C clock | GPIO3 (pin 5) | GP5 | GPIO22 | A5 |
| 5 | EN_B | **(Required)** High switches Channel B on | GPIO17 (pin 11) | GP6 | GPIO25 | D7 |

VLOGIC must be the host's logic voltage: 3.3 V for a Raspberry Pi, Pico, ESP32 or 3.3 V Arduino,
and 5 V only for a 5 V Arduino. On an Arduino Mega, SDA and SCL are pins 20 and 21.

EN_B can use any free GPIO; the table shows the one the examples use. It has a 10 kΩ pull-down on
the board, so Channel B stays off until your program drives it high.

The board has 10 kΩ I²C pull-ups to VLOGIC. The MCP4725 DAC is at address **0x60**, or **0x61**
with the ADDR jumper bridged: make sure no other device on the same I²C bus uses it.

## ADDR: I²C address jumper

Solder jumper on the front of the board, at the upper left above the J3 labels, marked JP1 (see
[Board overview](board-overview.md)). The addresses are printed on the back of the board.

- **Open (as supplied):** 0x60 (setpoint DAC) and 0x5A (display).
- **Bridged with solder:** 0x61 and 0x5B, for a second board on the same bus. See
  [Using two boards](two-boards.md).

## J4: Channel A output

2-pin, 2.54 mm pitch, below J3 and in the same orientation: pin 1 (square pad) is the pin nearest
the bottom edge of the board. 5.1 V at up to 2 A, to power the host. See [Powering the board](power.md).

| J4 pin | Signal | Connection | Raspberry Pi | Pico | ESP32 DevKit | Arduino Uno / Nano |
|---|---|---|---|---|---|---|
| 1 | GND | (Optional) Return for pin 2 | GND (pin 9) | GND | GND | GND |
| 2 | 5V | (Optional) Channel A output | 5V (pin 2) | VSYS | 5V | 5V |
