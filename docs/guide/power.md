# Powering the board

## Choosing an adapter

The board runs from a **regulated 12 V or 24 V DC adapter** with a **5.5 × 2.1 mm centre-positive
plug**. For full performance, 5 A on Channel B at any voltage up to 30 V, use a
**24 V 10 A (240 W) adapter**.

Lower-rated adapters reduce the available Channel B current. Maximum continuous Channel B current
with common adapters:

<!-- adapter-table start -->

| Adapter | Channel B at 6 V | 12 V | 24 V | 30 V |
|---|---|---|---|---|
| 12 V 2 A (24 W) | 2.6 A | 1.3 A | 0.6 A | 0.5 A |
| 12 V 5 A (60 W) | **5.0 A** | 3.8 A | 1.9 A | 1.5 A |
| 12 V 8.33 A (100 W) | **5.0 A** | **5.0 A** | 3.3 A\* | 2.5 A\* |
| 24 V 2.5 A (60 W) | **5.0 A** | 4.0 A | 1.9 A | 1.5 A |
| 24 V 5 A (120 W) | **5.0 A** | **5.0 A** | 4.0 A | 3.2 A |
| 24 V 10 A (240 W) | **5.0 A** | **5.0 A** | **5.0 A** | **5.0 A** |

<!-- adapter-table end -->

The figures assume a host drawing 1 A from Channel A, and an adapter 5 % below its rated
voltage.

\* With a 12 V adapter, Channel B steps up to 24 V and 30 V; these figures are set by the board's
current limit.

### Overload

- **Most rows:** the adapter's own overload protection activates. The board and a host powered from
  it switch off and restart. Use a larger adapter.
- **Rows marked \*:** the board limits Channel B and restarts it automatically. Channel A and the host
  keep running.

Choose an adapter whose row covers the motor board's current at the Channel B voltage.

!!! warning "Do not use"
    - An adapter or power supply set above 25 V, such as a 3D-printer supply that has been adjusted
      up.
    - A 24 V lead-acid battery system, which reaches 28–29 V while charging.
    - A 7S lithium-ion pack (up to 29.4 V).

    The input is designed for regulated 12 V and 24 V adapters. A higher voltage can damage the
    board and open the fuse, which is not user-serviceable.

## Powering the host from the board

Channel A provides 5.1 V at up to 2 A on J4 pin 2, so the host does not need its own supply:

- **Raspberry Pi:** connect J4 pin 2 to the Pi's 5V pin (pin 2 or 4) and J4 pin 1 to a GND pin, using
  short wires of 22 AWG or thicker. Thin or long jumper wires drop enough voltage at 2 A to make the
  Pi show its under-voltage warning.
- **Raspberry Pi Pico:** connect J4 pin 2 to VSYS and J4 pin 1 to GND.
- **ESP32 DevKit:** connect J4 pin 2 to the 5V pin and J4 pin 1 to GND.
- **Arduino Uno, Nano or Mega:** connect J4 pin 2 to the 5V pin and J4 pin 1 to GND. On a 5 V
  Arduino this also makes the Channel B setting more accurate, because the board's setpoint scales
  with VLOGIC: Channel A holds 5.02–5.19 V, where a computer's USB port can be anywhere from 4.75 V
  to 5.25 V.

An ideal diode on the board stops the host's own supply from feeding back into the board. Feeding
the other way depends on the host:

- **Raspberry Pi Pico and Arduino Nano** have a diode on their USB input, so their USB cable can stay
  connected while J4 powers them.
- **Raspberry Pi, Arduino Uno and Arduino Mega** do not. Power them from J4 or from their own USB
  supply, not both at once. To program an Uno or Mega over USB, disconnect J4 first.
- **Other hosts:** check the host's schematic for a diode on its USB input. If unsure, use one
  supply at a time.
