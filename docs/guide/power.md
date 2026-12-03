# Powering the board

## Choosing a supply

Use a **regulated 24 V DC supply rated at least 8 A, preferably 10 A (240 W)**, with a
**5.5 × 2.1 mm centre-positive plug**. Typical laptop-style 24 V "brick" supplies and 24 V LED
supplies with this plug are suitable.

| Your load | Supply current needed |
|---|---|
| Channel B at 30 V, 5 A, plus Channel A at 2 A | About 7.6 A |
| Channel B at 24 V, 5 A, plus Channel A at 2 A | About 6.2 A |
| Channel B at 12 V, 5 A, plus Channel A at 2 A | About 3.4 A |
| Channel B at 6 V, 5 A, plus Channel A at 2 A | About 1.9 A |

These figures assume a supply at 22.8 V (24 V − 5 %) and estimated efficiencies of 93 % for
Channel B and 85 % for Channel A. Final figures follow bench testing.

A supply smaller than this shuts down or restarts when the motors start.

!!! warning "Do not use"
    - A 3D-printer power supply that has been adjusted above 25 V.
    - A 24 V lead-acid battery system, which reaches 28–29 V while charging.
    - A 7S lithium-ion pack (up to 29.4 V).
    - Any supply with a centre-negative plug.

    The board's input is designed for a 24 V regulated supply only. A higher voltage or reversed
    polarity blows the fuse, which is not user-serviceable.

## Powering the host from the board

Channel A provides 5.1 V at up to 2 A on J3 pin 1, so the host does not need its own supply:

- **Raspberry Pi:** connect J3 pin 1 to the Pi's 5V pin (pin 2 or 4) and J3 pin 2 to GND, using
  short wires of 22 AWG or thicker. Thin or long jumper wires drop enough voltage at 2 A to make the
  Pi show its under-voltage warning.
- **Raspberry Pi Pico:** connect J3 pin 1 to VSYS.
- **ESP32 DevKit:** connect J3 pin 1 to the 5V pin.

You can leave the host's own USB supply connected as well: an ideal diode on the board stops the
two supplies feeding into each other.
