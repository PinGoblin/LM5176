# Features

## At a glance

- **6–30 V at 5 A continuous** from a single 12 V or 24 V adapter, up to 150 W
- **Set and switched by your microcontroller** over I²C, in 6.7 mV steps
- **Calibrated accuracy of ±0.06 V** with a multimeter and a two-minute guided routine
- **5.1 V at 2 A** to power the microcontroller from the same adapter
- **Works with Raspberry Pi, Raspberry Pi Pico, ESP32 and Arduino**, 3.3 V and 5 V
- **Two-digit display** of the Channel B setting, with fault codes
- **Reverse polarity protection**, surge suppressor and fuse on the input; ideal diodes on both
  outputs
- **Automatic recovery** from short circuits, overloads and communication faults
- **Python, MicroPython and Arduino libraries**, with calibration and diagnostic tools

## Power

- **Channel B: 6–30 V at 5 A continuous**, up to 150 W, from a TI LM5176 four-switch buck-boost
  controller.
- **Buck-boost conversion.** The same converter steps down, passes through and steps up, so the
  full 6–30 V range is available from a 12 V or a 24 V adapter. A 24 V 10 A adapter gives the full
  5 A at every voltage.
- **Reaches 30 V.** The setting range is designed so that the board delivers 30 V at the top of its
  range.
- **Channel A: 5.1 V at 2 A** for the microcontroller, from the same adapter. Precision 0.1 %
  feedback resistors hold it within 5.02–5.19 V, inside the 5 V limits of every supported host.
- **Frequency dithering** on Channel B's 212 kHz converter, for lower electrical noise.
- **Soft start** on Channel B.
- **Low standby power:** about 32 mW with Channel B off.

## Accuracy and calibration

- **Calibrated accuracy: ±0.06 V** across 6–30 V with three meter readings, and ±0.09 V with two.
- **Guided calibration.** A single command (Raspberry Pi), a REPL function (MicroPython) or an
  example sketch (Arduino) sets each voltage and asks for the meter reading.
- **Starts with two readings and grows.** Calibration takes readings at 8 V and 29 V, then offers
  more, at suggested settings or at the customer's own voltage, up to six. It is saved after every
  reading.
- **Reading checks.** Each reading is checked against the expected range and, from three readings,
  against the others. A reading that does not fit is asked for again before it is used.
- **Stored with the board's settings** on the Raspberry Pi and Pico, and used automatically every
  time a program starts. Each board on the bus has its own calibration.
- **Fine setting resolution:** about 6.7 mV per step with 3.3 V logic and 10 mV with 5 V logic.
- **Published accuracy figures** for every setting, before and after calibration, at 3.3 V and 5 V
  logic.

## Control and display

- **Voltage set by the host over I²C** and stored on the board. Channel B returns at its last
  voltage at the next power-up.
- **Switched by one GPIO (EN_B).** Channel B is off until the host switches it on.
- **Two-digit display** showing the Channel B setting while Channel B is on, with
  library-adjustable brightness.
- **Fault codes on the display.** Faults that leave Channel B running are shown alternately with
  the setting.
- **Status LEDs** for Channel A (5 V present) and Channel B (voltage present).
- **Two boards per host.** A solder jumper sets the second board's I²C address, for two
  independently controlled outputs.

## Protection and safety

- **Reverse polarity protection** on the power input, using an ideal diode with almost no voltage
  loss.
- **Surge suppressor (bidirectional TVS) and 15 A fast-acting fuse** on the input.
- **Channel B current limit, 5.3–7.2 A.**
- **Short-circuit protection with automatic restart.** Channel B resumes by itself once the short
  is removed, without a power cycle.
- **Over-voltage and over-temperature shutdown** with automatic recovery.
- **Ideal diodes on both outputs,** which prevent back-feed from the host's own supply into
  Channel A and from the load into Channel B.
- **Off by default.** A pull-down on EN_B keeps Channel B off until a program switches it on, and
  Channel B switches off when the host stops or loses power.
- **Safe first power-up.** A new board starts at the bottom of its range.
- **Setpoint verification.** The libraries read the setting back before switching Channel B on,
  and switch it off if the board stops holding the setting or stops answering.
- **Wiring checks.** The libraries detect an address jumper that does not match the program and a
  logic-voltage setting that does not suit the host, and say how to correct them.
- **Confirmation before calibration.** Calibration switches Channel B on only after the customer
  confirms that only the meter is connected.

## Microcontroller support

- **Raspberry Pi:** every model with the 40-pin header, with the Python library (Python 3.8 or
  later).
- **Raspberry Pi Pico and ESP32** with the MicroPython library.
- **Arduino:** Uno (R3 and R4), Nano, Mega, Nano 33, ESP32, RP2040 and other Arduino-compatible
  boards with I²C, with the Arduino library. Custom I²C pins and second I²C buses are supported.
- **3.3 V and 5 V logic.** The board's logic supply accepts 3.0–5.5 V, so it connects directly to
  3.3 V and 5 V microcontrollers.
- **Other hosts** with an I²C bus and one GPIO pin.

## Software and tools

- **One library for Raspberry Pi and MicroPython,** with the same interface on both, and an
  **Arduino library** with the same functions.
- **Automatic restore.** Channel B is switched back on at its last voltage when the program starts
  again, including after a power cut.
- **Run as a service** on the Raspberry Pi, so Channel B is on whenever the Pi is running.
- **Automatic fault recovery.** Each fault is reported once, with its cause and the recommended
  action, and clears by itself when the cause has gone.
- **Long setpoint memory life.** Writes to the board's memory are limited so that it lasts for
  more than 19 years of continuous changes.
- **Diagnostic report.** One command checks the I²C connection, other devices on the bus and the
  board's response, and prints a report with the likely cause and the fix.
- **Simulator** for developing and testing programs without the board.
- **Examples** for every host, including serial-monitor control, calibration and diagnostics on
  Arduino.

## Connections and mechanical

- **5.5 × 2.1 mm DC jack** rated 10 A for the adapter.
- **5.08 mm screw terminal** for Channel B, rated for the full 5 A. Takes 18–12 AWG wire.
- **5-pin 2.54 mm header** for the host: GND, logic supply, I²C and EN_B.
- **2-pin 2.54 mm header** for Channel A, to power the host.
- **69 × 65.5 mm, four-layer board** with four M2.5 mounting holes and a [mechanical drawing](mounting.md) for enclosure design.

## Documentation and support

- **Complete online manual:** safety, quick start, wiring for each host, calibration, a worked
  example, troubleshooting and a full programming reference.
- **Troubleshooting** organised by what you see, with a fault-code table.
- **Email support** from PinGoblin, assisted by the diagnostic report.

## Comparison

The PinGoblin 2 Channel DC to DC Converter compared with typical adjustable buck-boost modules:

| Feature | PinGoblin 2 Channel DC to DC Converter | Typical adjustable buck-boost modules |
|---|---|---|
| Output current | 5 A continuous from 6 V to 30 V | Often 2–3 A |
| Voltage setting | Set by the host over I²C, stored on the board | Potentiometer or front-panel buttons |
| Calibrated accuracy | ±0.06 V with a guided routine | Set by hand with a meter |
| On/off control from the host | ✓ | Not always provided |
| Display of the setting | ✓ With fault codes | Some models |
| Recovery after a short circuit | Automatic | Often requires a power cycle |
| 5 V supply for the host | ✓ 2 A | Uncommon |
| Back-feed protection on both outputs | ✓ Ideal diodes | Uncommon |
| Reverse polarity protection | ✓ | Varies |
| Microcontroller libraries | Python, MicroPython and Arduino, with calibration and diagnostics | Typically not provided |
