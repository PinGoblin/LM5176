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

- **Channel B current limit, 5.3–7.2 A.** A motor-board fault or a stall cannot draw more.
- **Short-circuit protection with automatic restart.** A short on Channel B stops the converter,
  which retries by itself; remove the short and it carries on. No power cycle is needed.
- **Over-voltage and over-temperature shutdown** in the LM5176, with automatic recovery.
- **Ideal diodes on both outputs.** The host's own USB supply cannot feed back into Channel A, and
  the motor board cannot feed back into Channel B.
- **Reverse polarity protection** on the input, using an ideal diode with almost no voltage loss.
- **Surge suppressor (TVS) and 15 A fuse** on the input.
- **Safe without a host.** Channel B has a pull-down on its enable line, so it stays off until a
  program switches it on.
- **Library safety checks.** The library checks the setpoint chip before every switch-on, never
  switches Channel B on with an invalid setting, and switches it off at once if the host's 3.3 V or
  I²C wires come loose.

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
- **Faults are reported once with the cause and what to do, and clear by themselves.**
- **Simulator** for developing and testing without the board.

## What sets the PinGoblin LM5176 apart

Compared with typical adjustable buck-boost modules, the PinGoblin LM5176 combines the following on
one board:

| Feature | PinGoblin LM5176 | Typical adjustable buck-boost modules |
|---|---|---|
| Output current | 5 A continuous from 6 V to 30 V | Often 2–3 A |
| Voltage setting | Set by the host over I²C, stored on the board | Potentiometer or front-panel buttons |
| On/off control from the host | ✓ | Often none |
| Recovery after a short circuit | Automatic | Often needs a power cycle |
| 5 V supply for the host | ✓ 2 A | Rarely |
| Back-feed protection on both outputs | ✓ Ideal diodes | Rarely |
| Reverse polarity protection | ✓ | Varies |
| Documented library with fault handling | Python and MicroPython | Usually none |
