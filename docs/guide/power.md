# Powering the board

## Choosing an adapter

The board runs from a **regulated 12 V or 24 V DC adapter** with a **5.5 × 2.1 mm centre-positive
plug**. For full performance, 5 A on Channel B at any voltage up to 30 V, use a
**24 V 10 A (240 W) adapter**.

Lower-rated adapters can be used, with reduced Channel B current. The table shows the most Channel B can
supply continuously with common adapters, at four output voltages:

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

The figures allow for a host drawing 1 A from Channel A, and an adapter 5 % below its rated
voltage. Final figures follow bench testing.

\* With a 12 V adapter, Channel B steps the voltage up for 24 V and 30 V, and the board's own current
limit sets these figures.

### If the load needs more than the adapter can supply

- **Most rows:** the adapter's own overload protection activates. The board and a host powered from
  it switch off and restart. Use a larger adapter.
- **Rows marked \*:** the board limits Channel B and restarts it automatically. Channel A and the host
  keep running.

To check what your fans need, add up the current the motor board draws at your Channel B voltage,
and choose a row that covers it.

!!! warning "Do not use"
    - An adapter or power supply set above 25 V, such as a 3D-printer supply that has been adjusted
      up.
    - A 24 V lead-acid battery system, which reaches 28–29 V while charging.
    - A 7S lithium-ion pack (up to 29.4 V).

    The input is designed for regulated 12 V and 24 V adapters. A higher voltage can damage the
    board and open the fuse, which is not user-serviceable.

## Powering the host from the board

Channel A provides 5.1 V at up to 2 A on J3 pin 1, so the host does not need its own supply:

- **Raspberry Pi:** connect J3 pin 1 to the Pi's 5V pin (pin 2 or 4) and J3 pin 2 to GND, using
  short wires of 22 AWG or thicker. Thin or long jumper wires drop enough voltage at 2 A to make the
  Pi show its under-voltage warning.
- **Raspberry Pi Pico:** connect J3 pin 1 to VSYS.
- **ESP32 DevKit:** connect J3 pin 1 to the 5V pin.

The host's own USB supply can remain connected: an ideal diode on the board prevents back-feed
between the two supplies.
