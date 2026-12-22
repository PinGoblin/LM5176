# Arduino notes

Installation is in Installing the software ([1 Channel](../../guide-1ch/installation.md), [2 Channel](../../guide/installation.md)) and the functions are
listed in the [Arduino reference](../reference/arduino.md).

## Logic voltage

Connect VLOGIC (J3 pin 2) to the board's logic supply and pass the same voltage to the library:

| Board | VLOGIC to | `vlogic` |
|---|---|---|
| Arduino Uno (R3 and R4), Nano, Mega (5 V) | 5V | `5.0`, or `5.1` when powered from J4 on the 2 Channel board |
| Nano 33, ESP32, RP2040 and other 3.3 V boards | 3.3V | `3.3` |

!!! warning "VLOGIC must match the board's logic voltage"
    Connect VLOGIC to 5V only on a 5 V Arduino. On a 3.3 V board, connect it to 3.3V: 5 V on
    VLOGIC puts 5 V on the board's SDA and SCL pins. On boards whose pins are 3.3 V only (ESP32,
    RP2040, SAMD, nRF52, STM32 and mbed boards), the library refuses a `vlogic` setting above 3.6 V.

## Setpoint accuracy with 5 V logic

The DAC runs from VLOGIC, so the output voltage scales with it. A 1 % error in the `vlogic`
figure moves the output channel by the amount in the last column of output accuracy ([1 Channel](../../guide-1ch/accuracy.md), [2 Channel](../../guide/accuracy.md)): about
0.24 V at 6 V and 0.06 V at 24 V.

| VLOGIC source | VLOGIC range | Pass as `vlogic` | Output shift at 6 V | At 12 V | At 24 V |
|---|---|---|---|---|---|
| J4 on the 2 Channel board | 5.02–5.19 V | `5.1` | ±0.4 V | ±0.3 V | ±0.1 V |
| A computer's USB port | 4.75–5.25 V | `5.0` | ±1.2 V | ±0.9 V | ±0.3 V |

These add to the part tolerances in output accuracy ([1 Channel](../../guide-1ch/accuracy.md),
[2 Channel](../../guide/accuracy.md)). For the best accuracy, measure the Arduino's 5V pin with the
Arduino powered the way it normally runs, and pass the measured value.

On the 2 Channel board, power the Arduino from J4: its voltage varies least. Disconnect J4 before
plugging in the USB cable: see
[Powering the host from the board](../../guide/power.md#powering-the-host-from-the-board).

A calibration made with one VLOGIC holds at another, as long as each sketch is given the VLOGIC
measured in its own conditions. Calibration runs on USB power, because the Serial Monitor needs the
USB cable: enter VLOGIC measured on USB in the Calibrate sketch, and VLOGIC measured on the normal
supply in your own sketch. A computer's USB voltage can drift by a few hundredths of a volt while
you calibrate, which adds up to about ±0.1 V at 6 V and less at higher settings.

## Fault messages

Faults are not exceptions on an Arduino. Each failing call returns `false` (or, for `poll()`, the
fault), `lastError()` gives the fault and `lastErrorMessage()` gives the cause and action. Pass a
stream to `setErrorStream()` to have each new fault printed once:

```cpp
Serial.begin(115200);
board.setErrorStream(&Serial);
```

## Custom I²C pins

`begin()` starts `Wire` with the board's default pins. To use other pins, start `Wire` yourself
and pass `false`:

```cpp
Wire.begin(21, 22);          // ESP32: SDA, SCL
board.begin(false);
```

To use a second bus, pass it to the constructor: `LM5176PowerBoard board(7, 3.3, Wire1);`.

## Differences from the Python library

- **No restore at start-up.** A sketch runs from `setup()` after every power-up and reset, so it
  calls `enable()` itself. The voltage last stored is still in the DAC's EEPROM and is shown by
  `savedSetpoint()`.
- **`vlogic`** accepts 3.0–5.5 V (3.0–3.6 V on 3.3 V-only boards). The Python library accepts
  3.0–3.6 V, because all its hosts are 3.3 V.
- **No `close()`.** There is no program exit on an Arduino; call `save()` before a planned power-off
  if the setpoint changed in the last 10 minutes.

## Examples

| Example | What it does |
|---|---|
| Basic | Switches the output channel on at 12 V and prints its state, including any fault code, every second |
| SerialControl | Sets the voltage and switches the output channel from the Serial Monitor |
| Calibrate | Calibrates the output channel with a meter and prints the lines to paste into your sketch: see Calibrating the output channel ([1 Channel](../../guide-1ch/calibration.md), [2 Channel](../../guide/calibration.md)) |
| Diagnose | Checks the I²C connection and prints a report for PinGoblin support: see Diagnostic report ([1 Channel](../../guide-1ch/troubleshooting.md#diagnostic-report), [2 Channel](../../guide/troubleshooting.md#diagnostic-report)) |

Open them from **File → Examples → PinGoblin_LM5176**. On an Uno, Basic uses about 10 kB of flash
and 450 bytes of RAM.
