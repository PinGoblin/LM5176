# LEDs

| LED | Colour | On | Off |
|---|---|---|---|
| D2 (5V) | Green | 5 V is present on J4 pin 2: normally Channel A, with the adapter connected. It also lights if the host's own supply feeds J4 pin 2 | No adapter (and no host supply on J4 pin 2), centre-negative adapter, or the fuse has opened |
| D3 (CH B) | Green | Channel B has voltage on it. Brighter at higher voltages | Channel B is off |

D3 is lit by the output voltage itself, so it is dim at 6 V and bright at 30 V. If D3 flashes repeatedly
with a load connected, Channel B is restarting after a short circuit or overload: see
[Troubleshooting](troubleshooting.md).
