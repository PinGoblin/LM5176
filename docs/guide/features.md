# Features

## Outputs

- **Channel B: 6–30 V at 5 A continuous**, from a TI LM5176 four-switch buck-boost controller. The
  same converter steps down, passes through and steps up, so the full 6–30 V range is available
  from a 12 V or 24 V adapter, and the full 5 A across the range from a 24 V 10 A adapter.
- **Set by the host** over I²C, in steps of about 6.7 mV. The voltage is stored on the board and
  restored at the next power-up.
- **Switched by one GPIO (EN_B).** Off until the host switches it on, and off whenever the host's
  program stops or the host loses power.
- **Channel A: 5.1 V at 2 A** to power the host from the same supply. Set to suit the Raspberry
  Pi (above its 4.63 V under-voltage warning) without exceeding the 5.5 V limit of Arduino and Pico
  boards: 5.02–5.19 V across all part tolerances.

## Protection

- **Channel B current limit, 5.3–7.2 A**, which limits the output current during a motor-board fault or stall.
- **Short-circuit protection with automatic restart.** A short on Channel B stops the converter,
  which retries periodically. The output resumes automatically once the short is removed, without
  a power cycle.
- **Over-voltage and over-temperature shutdown** in the LM5176, with automatic recovery.
- **Ideal diodes on both outputs**, which prevent back-feed from the host's own USB supply into
  Channel A and from the motor board into Channel B.
- **Reverse polarity protection** on the input, using an ideal diode with almost no voltage loss.
- **Surge suppressor (TVS) and 15 A fuse** on the input.
- **Off by default.** Channel B has a pull-down on its enable line, so it remains off until a
  program switches it on.
- **Library safety checks.** The library verifies the setpoint before each switch-on, switches
  Channel B on only with a valid setting, and switches it off if communication with the setpoint
  chip is lost.

## Connections

- **5.5 × 2.1 mm DC jack** (10 A) for a 12 V or 24 V adapter.
- **XT30 socket** for Channel B, to plug straight into the motor board's power lead.
- **One 6-pin 2.54 mm header** for the host: 5 V out, GND, 3.3 V logic supply, I²C and EN_B.
- **Four M2.5 mounting holes.**

## Software

- **Python library for the Raspberry Pi and MicroPython library** for the Pico and ESP32, from one
  code base with one interface.
- **Restores Channel B** at its last voltage when a program starts, so a service that restarts
  keeps the motor board powered.
- **Faults are reported once, with the cause and the recommended action, and clear automatically.**
- **Simulator** for developing and testing without the board.

## What sets the PinGoblin LM5176 apart

Compared with typical adjustable buck-boost modules, the PinGoblin LM5176 combines the following on
one board:

| Feature | PinGoblin LM5176 | Typical adjustable buck-boost modules |
|---|---|---|
| Output current | 5 A continuous from 6 V to 30 V | Often 2–3 A |
| Voltage setting | Set by the host over I²C, stored on the board | Potentiometer or front-panel buttons |
| On/off control from the host | ✓ | Not always provided |
| Recovery after a short circuit | Automatic | Often requires a power cycle |
| 5 V supply for the host | ✓ 2 A | Uncommon |
| Back-feed protection on both outputs | ✓ Ideal diodes | Uncommon |
| Reverse polarity protection | ✓ | Varies |
| Documented library with fault handling | Python and MicroPython | Typically not provided |
