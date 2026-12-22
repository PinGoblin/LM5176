# Programming the board

Two libraries set and switch the output channel of the PinGoblin 1 Channel and
2 Channel DC to DC Converters: the 6–30 V, 5 A general-purpose supply. They have the same functions and behave the same way:

| Library | Hosts | Installation |
|---|---|---|
| `pingoblin_lm5176` (Python and MicroPython) | Raspberry Pi (Python 3.8 or later), Raspberry Pi Pico, ESP32 and other MicroPython boards | Installing the software ([1 Channel](../guide-1ch/installation.md), [2 Channel](../guide/installation.md)) |
| `PinGoblin_LM5176` (Arduino) | Arduino Uno (R3 and R4), Nano, Mega and other 5 V boards; Nano 33, ESP32 and other 3.3 V boards | Installing the software ([1 Channel](../guide-1ch/installation.md), [2 Channel](../guide/installation.md)) |

The Python library needs no third-party packages apart from gpiozero on a Raspberry Pi, which
Raspberry Pi OS includes. The Arduino library needs only `Wire`.

The board has two chips on the I²C bus:

| Chip | Function | Address |
|---|---|---|
| MCP4725 | 12-bit DAC that sets the output voltage, with EEPROM for the power-up value | 0x60, or 0x61 with the ADDR jumper bridged |
| AW9523B | Drives the setpoint display. Answers only while the output channel is on | 0x5A, or 0x5B with the ADDR jumper bridged |

These pages call the board's adjustable output the **output channel**, and the host connection that
switches it the **enable pin**. The names printed on the board depend on the model:

| Board | Output channel | Enable pin (J3 pin 5) |
|---|---|---|
| 1 Channel DC to DC Converter | OUT | EN_A |
| 2 Channel DC to DC Converter | ChB | EN_B |

The LM5176 converter itself has no I²C connection. The host switches it on and off through the enable pin
(J3 pin 5).

## Contents

Read these in order:

1. [Programming concepts](guide/concepts.md): setpoint, switching, polling, saving and faults, with
   Python and Arduino code.
2. Notes for your host:
    - [Running as a service](guide/service.md): Raspberry Pi, keep the output channel on whenever the Pi runs.
    - [MicroPython notes](guide/micropython.md): Pico and ESP32.
    - [Arduino notes](guide/arduino.md): 5 V hosts, setpoint accuracy, custom I²C pins.
3. Output accuracy ([1 Channel](../guide-1ch/accuracy.md), [2 Channel](../guide/accuracy.md)): the measured output voltage against the setting.
4. [Safety and limits](guide/safety.md): limits the libraries enforce.
5. [Testing without hardware](guide/testing.md): the Python simulator.

Reference:

- **Python and MicroPython:** [PowerBoard](reference/board.md), [MCP4725 DAC](reference/mcp4725.md),
  [Setpoint display](reference/display.md), [Calibration](reference/calibration.md),
  [Diagnostic report](reference/diagnose.md), [Enable pin](reference/pins.md),
  [I²C bus and errors](reference/bus.md), [Simulator](reference/mock.md).
- **Arduino:** [LM5176PowerBoard](reference/arduino.md).
