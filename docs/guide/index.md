# User Guide

The PinGoblin LM5176 power board converts one 12 V or 24 V DC adapter into two supplies:

- **Channel A: 5.1 V at 2 A** for the host (Raspberry Pi, Pico, ESP32 or Arduino). On whenever the
  adapter is connected.
- **Channel B: 6–30 V at 5 A** for the PinGoblin motor board, set by the host over I²C and switched
  on and off by one GPIO. The motor board drives the fans and controls their speed; this board
  supplies its power.

A 24 V 10 A adapter gives full performance.

Channel B uses a TI LM5176 buck-boost controller, so its output can be below, equal to or above the
adapter voltage.

- 5 A continuous on Channel B at any voltage from 6 V to 30 V (up to 150 W)
- Host-set voltage, about 6.7 mV per step, remembered by the board for the next power-up
- Channel B restored at its last voltage when the program restarts, including after a power
  interruption, and restarted automatically after a short circuit
- Current limit, short-circuit protection with automatic restart, and over-voltage protection
- Ideal diodes on both outputs to prevent back-feed from the host and the motor board
- Reverse polarity protection, surge suppressor and 15 A fuse on the input
- Python and MicroPython library with the same interface on both, and an Arduino library

See [Features](features.md) for the full list.

## Getting started

1. Find your way around the board: [Board overview](board-overview.md).
2. Read [Important safety information](safety.md).
3. Choose an adapter: [Powering the board](power.md).
4. Wire the board and switch Channel B on: [Quick start](quick-start.md).
5. See the three PinGoblin boards working together: [Worked example: two 24 V fans](worked-example.md).
6. Keep Channel B on whenever the host runs: [Running as a service](../api/guide/service.md).

If something does not work, see [Troubleshooting](troubleshooting.md).
