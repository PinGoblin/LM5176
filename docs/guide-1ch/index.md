# PinGoblin 1 Channel DC to DC Converter: user manual

![PinGoblin 1 Channel DC to DC Converter, with the display showing a setting of 24 V](../images/1ch/board.png){ width="680" }

The PinGoblin 1 Channel DC to DC Converter turns a 12–30 V DC input into an adjustable **6–30 V,
5 A** output. The host (Raspberry Pi, Pico, ESP32 or Arduino) sets the voltage over I²C and switches
the output on and off with one GPIO.

The input can be a 12 V or 24 V supply, or a 24 V battery pack. The converter uses a TI LM5176
buck-boost controller, so the output can be below, equal to or above the input voltage. Typical
loads are motors and motor driver boards such as the PinGoblin DRV8874, LED lighting, pumps and
solenoids.

- 5 A continuous at any voltage from 6 V to 30 V (up to 150 W)
- Host-set voltage, about 6.7 mV per step, remembered by the board for the next power-up
- Calibrated accuracy of ±0.06 V with a multimeter and a guided routine
- Two-digit display of the voltage setting, with fault codes
- Works with Raspberry Pi, Raspberry Pi Pico, ESP32 and Arduino, at 3.3 V or 5 V logic
- Reverse polarity protection on the input and the output
- Current limit, short-circuit protection with automatic restart, and over-voltage protection
- Python, MicroPython and Arduino libraries, with calibration and diagnostic tools

See [Features](features.md) for the full list.

## How to use this manual

The manual follows the order you set the board up in:

1. **Getting started**
    1. [Important safety information](safety.md): read before connecting power.
    2. [Board overview](board-overview.md): where everything is.
    3. [Connectors](connectors.md): what to wire to each terminal and pin, for each host.
    4. [Powering the board](power.md): choosing a supply or battery.
    5. [Installing the software](installation.md): Raspberry Pi, MicroPython or Arduino.
    6. [Quick start](quick-start.md): switch the output on.
    7. [Calibrating the output](calibration.md) (optional): a one-off measurement with a meter that
        makes the output accurate to about ±0.06 V.
2. **Using the board**
    1. [Worked example: two motors](worked-example.md): the converter with a motor driver board.
    2. [Using two boards](two-boards.md): two boards on one host.
    3. [LEDs and display](leds.md): what the LEDs and the display show.
3. **Reference:** [Features](features.md), [Specifications](specifications.md),
   [Mounting and enclosures](mounting.md) and [Output accuracy](accuracy.md).
4. **Help:** [Troubleshooting](troubleshooting.md) and [Glossary](glossary.md).

To write your own programs, continue with [Programming the board](../api/index.md).
