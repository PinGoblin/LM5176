# Powering the board

The board runs from **12–30 V DC** at J1: a regulated 12 V or 24 V supply, or a 24 V battery pack.
See [Connectors](connectors.md#j1-dc-input) for the wiring.

## Choosing a supply

For full performance, 5 A at any voltage up to 30 V, use a **24 V 10 A (240 W) supply**. Maximum
continuous output current with common supplies:

<!-- adapter-table start -->

| Supply | Output at 6 V | 12 V | 24 V | 30 V |
|---|---|---|---|---|
| 12 V 2 A (24 W) | 3.5 A | 1.7 A | 0.9 A | 0.7 A |
| 12 V 5 A (60 W) | **5.0 A** | 4.3 A | 2.1 A | 1.7 A |
| 12 V 10 A (120 W) | **5.0 A** | **5.0 A** | 3.3 A\* | 2.5 A\* |
| 24 V 2.5 A (60 W) | **5.0 A** | 4.4 A | 2.1 A | 1.7 A |
| 24 V 5 A (120 W) | **5.0 A** | **5.0 A** | 4.3 A | 3.4 A |
| 24 V 10 A (240 W) | **5.0 A** | **5.0 A** | **5.0 A** | **5.0 A** |
| 24 V battery, 21 V | **5.0 A** | **5.0 A** | **5.0 A** | 4.5 A\* |
| 24 V battery, 23 V or above | **5.0 A** | **5.0 A** | **5.0 A** | **5.0 A** |

<!-- adapter-table end -->

The figures for supplies assume a voltage 5 % below the rated value. The battery rows assume a
battery rated to deliver at least 10 A; the voltage is measured at J1 with the load running.

\* The output is above the input voltage; these figures are set by the board's current limit.

Choose a supply whose row covers your load's current at the output voltage you need.

### Overload

- **Most rows:** the supply's own overload protection activates, and the board switches off and
  restarts with it. Use a larger supply.
- **Rows marked \*:** the board limits the output and restarts it automatically.

The host runs from its own supply, so it keeps running in both cases.

## Using a 24 V battery

Lead-acid (12-cell), LiFePO₄ (8-cell) and lithium-ion (7-cell) 24 V packs are suitable. The pack can
stay connected while it is charged, provided the charging voltage does not exceed 30 V.

- **Low-voltage cut-off:** use a pack with a built-in battery management system (BMS), or fit a
  separate low-voltage disconnect set for your battery. This protects the battery from
  over-discharge.
- **Fuse:** fit a 15 A fuse in the positive lead, close to the battery.
- **Connecting:** wire J1 first, check the polarity, then connect the battery through its own
  connector or a switch.
- **Storage:** with the output off, the board draws about 0.6 mA from the battery (14 mAh per day).
  Disconnect the battery for long-term storage.

## Powering the host

The host needs its own supply, for example a Raspberry Pi's USB-C supply or a USB cable to a Pico,
ESP32 or Arduino. It powers the board's logic through VLOGIC (J3 pin 2), which draws up to 25 mA.

The host and the board can be switched on in either order. The output stays off until the host's
program switches it on.
