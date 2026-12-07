# Features

## Outputs

- **Channel B: 6–30 V at 5 A continuous**, from a TI LM5176 four-switch buck-boost controller. The
  same converter steps down, passes through and steps up, so the full 6–30 V range is available
  from a 12 V or 24 V adapter, and the full 5 A across the range from a 24 V 10 A adapter.
- **Set by the host** over I²C, in steps of about 6.7 mV. The voltage is stored on the board and
  restored at the next power-up.
- **Switched by one GPIO (EN_B).** Off until the host switches it on, and off whenever the host's
  program stops or the host loses power.
- **Optional calibration** with a multimeter: Channel B within about ±0.06 V from 6 V to 30 V.
- **Two-digit display** of the Channel B setting while Channel B is on.
- **Channel A: 5.1 V at 2 A** to power the host from the same adapter: 5.02–5.19 V across all
  component tolerances.

## Protection

- **Channel B current limit, 5.3–7.2 A.**
- **Short-circuit protection with automatic restart.** A short on Channel B stops the converter,
  which retries periodically. The output resumes automatically once the short is removed, without
  a power cycle.
- **Over-voltage and over-temperature shutdown** in the LM5176, with automatic recovery.
- **Ideal diodes on both outputs**, which prevent back-feed from the host's own USB supply into
  Channel A and from the load into Channel B.
- **Reverse polarity protection** on the input, using an ideal diode with almost no voltage loss.
- **Surge suppressor (TVS) and 15 A fuse** on the input.
- **Off by default.** Channel B has a pull-down on its enable line, so it remains off until a
  program switches it on.
- **Library safety checks.** The libraries verify the setpoint before each switch-on, switch
  Channel B on only with a valid setting, and switch it off if communication with the setpoint
  chip is lost.

## Connections

- **5.5 × 2.1 mm DC jack** (10 A) for a 12 V or 24 V adapter.
- **XT30 socket** for Channel B, connected to the load with an XT30 lead.
- **5-pin 2.54 mm header** for the host: GND, logic supply (3.3 V or 5 V), I²C and EN_B.
- **2-pin 2.54 mm header** for Channel A: 5.1 V and GND to power the host.
- **Four M2.5 mounting holes.**
- **Two boards per host.** A solder jumper sets the second board's I²C address.

## Software

- **Python library for the Raspberry Pi and MicroPython library** for the Pico and ESP32, from one
  code base with one interface.
- **Arduino library** for 5 V and 3.3 V Arduino boards, with the same functions.
- **Restores Channel B** at its last voltage when the program starts.
- **Faults are reported once, with the cause and the recommended action, and clear automatically.**
- **Simulator** for developing and testing without the board.

## Comparison

The PinGoblin LM5176 compared with typical adjustable buck-boost modules:

| Feature | PinGoblin LM5176 | Typical adjustable buck-boost modules |
|---|---|---|
| Output current | 5 A continuous from 6 V to 30 V | Often 2–3 A |
| Voltage setting | Set by the host over I²C, stored on the board | Potentiometer or front-panel buttons |
| On/off control from the host | ✓ | Not always provided |
| Recovery after a short circuit | Automatic | Often requires a power cycle |
| 5 V supply for the host | ✓ 2 A | Uncommon |
| Back-feed protection on both outputs | ✓ Ideal diodes | Uncommon |
| Reverse polarity protection | ✓ | Varies |
| Documented library with fault handling | Python, MicroPython and Arduino | Typically not provided |
