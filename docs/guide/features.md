# Features

## Outputs

- **Channel B: 6–30 V at 5 A continuous**, from a TI LM5176 four-switch buck-boost controller. The
  same converter steps down, passes through and steps up, so the full 6–30 V range is available
  from a 24 V supply, at the full 5 A across the range.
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
- **Ideal diode on the input**, with almost no voltage loss.
- **Surge suppressor (TVS) and 15 A fuse** on the 24 V input.
- **Safe without a host.** Channel B has a pull-down on its enable line, so it stays off until a
  program switches it on.
- **Library safety checks.** The library checks the setpoint chip before every switch-on, never
  switches Channel B on with an invalid setting, and switches it off at once if the host's 3.3 V or
  I²C wires come loose.

## Connections

- **5.5 × 2.1 mm DC jack** (10 A) for the 24 V supply.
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

## Comparison

Two common alternatives for an adjustable 6–30 V supply are the Pololu S18V20AHV step-up/step-down
regulator and the generic ZK-4KX buck-boost module.

| | PinGoblin LM5176 | Pololu S18V20AHV | ZK-4KX module |
|---|---|---|---|
| Output range | 6–30 V | 9–30 V | 0.5–30 V |
| Output current | **5 A continuous** across the range | About 2 A with input close to output | 3 A continuous, 4 A with extra cooling; 35 W without |
| Set by | **Host over I²C** | Potentiometer | Buttons and knob |
| Switched by the host | **Yes (EN_B)** | Yes (ENABLE pin) | No |
| Recovery after a protection trip | **Automatic** | Not stated | Input power must be switched off and on |
| Reverse-polarity protection | No: a reversed supply blows the fuse | Yes | Yes |
| 5 V supply for the host | **Yes, 2 A** | No | No |
| Input voltage | 24 V supply only | 3–30 V | 5–30 V |
| Display | No | No | Yes |

Where it falls short: the PinGoblin LM5176 needs a 24 V supply, while both alternatives accept a wide
input range; a reversed supply blows its fuse, which both alternatives survive; and it has no display. It is also larger than the Pololu regulator (83 × 60.5 mm
against 43 × 21 mm). Its continuous ratings are confirmed by bench testing before release.

Sources: [Pololu S18V20AHV](https://www.pololu.com/product/2573/specs),
[ZK-4KX (Heemol manual)](https://manuals.plus/asin/B0D44JVLTM),
[ZK-4KX (ampul.eu)](https://ampul.eu/en/voltage-converters/6832-dc-dc-converter-zk-4kx-buck-boost-with-lcd-cc-cv-5-30v-to-05-30v-0-4a-50w),
[ZK-4KX manual (ja-bots.com)](https://ja-bots.com/wp-content/uploads/2025/03/ZK-4KX.pdf).
