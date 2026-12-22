# Connectors

## J1 and J2 pinout

![J1 DC input polarity and J2 output polarity](../images/1ch/pinout-power.png){ width="620" }

J1 and J2 are 5.08 mm screw terminals that take wire up to 12 AWG (2.5 mm²). Strip about 6 mm and
tighten the screw firmly.

## J1: DC input

12–30 V DC, from a 12 V or 24 V supply or a 24 V battery pack. The wires enter from the top edge of
the board. See [Powering the board](power.md).

| Contact | Signal | Connection |
|---|---|---|
| + (right) | Input positive | **(Required)** Supply or battery positive |
| − (left) | GND | **(Required)** Supply or battery negative |

**Wire:** 16 AWG (1.5 mm²) or thicker.

## J2: Output

6–30 V at up to 5 A. The wires enter from the bottom edge of the board.

| Contact | Signal | Connection |
|---|---|---|
| + (right) | Output positive, 6–30 V | **(Required)** Load positive |
| − (left) | Load return | **(Required)** Load negative |

- **Wire:** 18 AWG (0.75 mm²) or thicker, for both contacts.
- **J2 "−" is the load's return, not a general ground.** Connect only the load to it: use J3 pin 1
  for the host's ground and J1 "−" for the supply.
- **Another PinGoblin board:** connect J2 to that board's screw-terminal power input (for example
  J2 VIN on the DRV8874 motor board), "+" to "+" and "−" to "−".

## J3: Host header

![Pinout of J3, the host connection](../images/1ch/pinout-headers.png){ width="620" }

5-pin, 2.54 mm pitch. Pin 1 (square pad) is the pin nearest the bottom edge of the board.

| J3 pin | Signal | Connection | Raspberry Pi | Pico | ESP32 DevKit | Arduino Uno / Nano |
|---|---|---|---|---|---|---|
| 1 | GND | **(Required)** | GND (pin 6) | GND | GND | GND |
| 2 | VLOGIC | **(Required)** The host's logic supply, 3.3 V or 5 V: powers the DAC, display and I²C pull-ups | 3V3 (pin 1) | 3V3(OUT) | 3V3 | 5V |
| 3 | SDA | **(Required)** I²C data | GPIO2 (pin 3) | GP4 | GPIO21 | A4 |
| 4 | SCL | **(Required)** I²C clock | GPIO3 (pin 5) | GP5 | GPIO22 | A5 |
| 5 | EN_A | **(Required)** High switches the output on | GPIO17 (pin 11) | GP6 | GPIO25 | D7 |

VLOGIC must be the host's logic voltage: 3.3 V for a Raspberry Pi, Pico, ESP32 or 3.3 V Arduino,
and 5 V only for a 5 V Arduino. On an Arduino Mega, SDA and SCL are pins 20 and 21.

EN_A can use any free GPIO; the table shows the one the examples use. It has a 10 kΩ pull-down on
the board, so the output stays off until your program drives it high.

The board has 10 kΩ I²C pull-ups to VLOGIC. The MCP4725 DAC is at address **0x60**, or **0x61**
with the ADDR jumper bridged: make sure no other device on the same I²C bus uses it.

## ADDR: I²C address jumper

Solder jumper on the front of the board, at the top edge above the display, marked JP1 (see
[Board overview](board-overview.md)). The addresses are printed on the back of the board.

- **Open (as supplied):** 0x60 (setpoint DAC) and 0x5A (display).
- **Bridged with solder:** 0x61 and 0x5B, for a second board on the same bus. See
  [Using two boards](two-boards.md).
