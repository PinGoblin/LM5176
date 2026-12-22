# PinGoblin 2 Channel DC to DC Converter: user manual

The PinGoblin 2 Channel DC to DC Converter converts one 12 V or 24 V DC adapter into two supplies:

- **Channel A: 5.1 V at 2 A** for the host (Raspberry Pi, Pico, ESP32 or Arduino). On whenever the
  adapter is connected.
- **Channel B: 6–30 V at 5 A** for your load, set by the host over I²C and switched on and off by
  one GPIO. Typical loads are motors and motor driver boards such as the PinGoblin DRV8874, LED
  lighting, pumps and solenoids.

A 24 V 10 A adapter gives full performance.

Channel B uses a TI LM5176 buck-boost controller, so its output can be below, equal to or above the
adapter voltage.

- 5 A continuous on Channel B at any voltage from 6 V to 30 V (up to 150 W)
- Host-set voltage, about 6.7 mV per step, remembered by the board for the next power-up
- Calibrated accuracy of ±0.06 V with a multimeter and a guided routine
- Two-digit display of the Channel B setting, with fault codes
- Works with Raspberry Pi, Raspberry Pi Pico, ESP32 and Arduino, at 3.3 V or 5 V logic
- Channel B restored at its last voltage when the program restarts, including after a power
  interruption, and restarted automatically after a short circuit
- Current limit, short-circuit protection with automatic restart, and over-voltage protection
- Ideal diodes on both outputs to prevent back-feed from the host and the load
- Reverse polarity protection, surge suppressor and 15 A fuse on the input
- Python and MicroPython library with the same interface on both, and an Arduino library, with
  calibration and diagnostic tools

See [Features](features.md) for the full list.

## How to use this guide

The guide follows the order you set the board up in:

1. **Getting started**
    1. [Important safety information](safety.md): read before connecting power.
    2. [Board overview](board-overview.md): where everything is.
    3. [Connectors](connectors.md): what to wire to each pin, for each host.
    4. [Powering the board](power.md): choosing an adapter, and powering the host from the board.
    5. [Installing the software](installation.md): Raspberry Pi, MicroPython or Arduino.
    6. [Quick start](quick-start.md): switch Channel B on.
    7. [Calibrating Channel B](calibration.md) (optional): a one-off measurement with a meter that
        makes Channel B accurate to about ±0.06 V.
2. **Using the board**
    1. [Worked example: two motors](worked-example.md): the three PinGoblin boards working together.
    2. [Using two boards](two-boards.md): two boards on one host.
    3. [LEDs and display](leds.md): what the LEDs and the display show.
3. **Reference:** [Features](features.md) and [Specifications](specifications.md).
4. **Help:** [Troubleshooting](troubleshooting.md) and [Glossary](glossary.md).

To write your own programs, continue with [Programming the board](../api/index.md).
