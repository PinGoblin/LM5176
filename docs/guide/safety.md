# Important safety information

Read these before connecting power.

!!! danger "Use only a regulated 12 V or 24 V DC adapter"
    The input is designed for 12 V and 24 V adapters (11.4–25.2 V). A supply above about 26 V, a
    supply trimmed up to 28–29 V, or a 24 V battery system while it is charging can damage the surge
    suppressor and open the fuse. The fuse is not user-serviceable.

- **VLOGIC (J3 pin 3) must go to the host's 3.3 V pin, never 5 V.** The I²C lines are pulled up
  to VLOGIC; 5 V on these lines can damage a Raspberry Pi, Pico or ESP32.
- **Never connect Channel B or the adapter to J3.** J3 is for the host only.
- **Connect the XT30 lead before switching the supply on**, and switch the supply off before
  unplugging it. Connecting to a live output can cause arcing at the contacts.
- **Channel B can reach about 31 V.** At the 30 V setting, part tolerances allow up to about 31 V.
  Only connect loads rated for this, such as the PinGoblin motor board.
- **Use wire rated for the current.** Use 16–18 AWG wire for Channel B (5 A) and keep it short.
- **The converter becomes hot.** At full load the inductor and transistors in the middle of the
  board can become hot. Allow airflow and do not touch them during operation.
- **Mount the board on standoffs**, away from metal surfaces, using the four M2.5 holes.
- **Do not use the board if it is damaged or wet, or if the fuse has opened.** A board that has lost
  power for no other apparent reason should be returned for repair or replacement.
