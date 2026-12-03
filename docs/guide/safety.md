# Important safety information

Read these before connecting power.

!!! danger "Use only a regulated 24 V DC supply, centre positive"
    The input is designed for a 24 V supply (22.8–25.2 V). A supply above about 26 V, a supply
    trimmed up to 28–29 V, or a 24 V battery system while it is charging destroys the surge
    suppressor and blows the fuse. A supply with the wrong polarity (centre negative) also blows the
    fuse. The fuse is not user-serviceable.

- **VLOGIC (J3 pin 3) must go to the host's 3.3 V pin, never 5 V.** The I²C lines are pulled up
  to VLOGIC; 5 V on them damages a Raspberry Pi, Pico or ESP32.
- **Never connect Channel B or the 24 V supply to J3.** J3 is for the host only.
- **Connect the XT30 lead before switching the supply on**, and switch the supply off before
  unplugging it. Plugging into a live 30 V output makes a spark at the contacts.
- **Channel B can reach about 31 V.** At the 30 V setting, part tolerances allow up to about 31 V.
  Only connect loads rated for this, such as the PinGoblin motor board.
- **Use wire rated for the current.** Use 16–18 AWG wire for Channel B (5 A) and keep it short.
- **The converter gets warm.** At full load the inductor and transistors in the middle of the board
  get hot. Allow airflow and do not touch them while running.
- **Mount the board on standoffs**, away from metal surfaces, using the four M2.5 holes.
- **Do not use the board if it is damaged, wet or has a blown fuse.** A board that has lost power
  for no other reason should be returned for repair or replaced.
