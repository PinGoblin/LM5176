# User Guide

The PinGoblin LM5176 power board turns one 12 V or 24 V DC adapter into the two supplies a fan or
ventilation system needs. A 24 V 10 A adapter gives full performance:

- **Channel A: 5.1 V at 2 A** for the host (Raspberry Pi, Pico or ESP32). On whenever the
  adapter is connected.
- **Channel B: 6–30 V at 5 A** for the PinGoblin motor board, set by the host over I²C and switched
  on and off by one GPIO. The motor board drives the fans and controls their speed; this board
  supplies its power.

Channel B uses a TI LM5176 four-switch buck-boost converter, so it can give any voltage from 6 V to
30 V from the adapter: below the supply voltage, equal to it or above it.

- 5 A continuous on Channel B at any voltage from 6 V to 30 V (up to 150 W)
- Host-set voltage, about 6.7 mV per step, remembered by the board for the next power-up
- Channel B restarts automatically after a program restart, a power interruption or a short circuit
- Current limit, short-circuit protection with automatic restart, and over-voltage protection
- Ideal diodes on both outputs to prevent back-feed from the host and the motor board
- Reverse polarity protection, surge suppressor and 15 A fuse on the input
- Python and MicroPython library with the same interface on both

See [Features](features.md) for the full list.

## Getting started

1. Find your way around the board: [Board overview](board-overview.md).
2. Read [Important safety information](safety.md).
3. Choose an adapter: [Powering the board](power.md).
4. Wire the board and switch Channel B on: [Quick start](quick-start.md).
5. See the three PinGoblin boards working together: [Worked example: two 24 V fans](worked-example.md).
6. Keep Channel B on whenever the host runs: [Running as a service](../api/guide/service.md).

If something does not work, see [Troubleshooting](troubleshooting.md).
