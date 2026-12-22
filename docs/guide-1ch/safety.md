# Important safety information

Read these before connecting power to the PinGoblin 1 Channel DC to DC Converter.

!!! danger "Maximum input: 30 V DC"
    Use a regulated 12 V or 24 V DC supply, or a 24 V battery pack. A higher voltage, such as a 36 V
    battery pack, can damage the board and open the fuse. The fuse is not user-serviceable.

- **Check "+" and "−" at both terminals before switching on.** The input (J1) and the output (J2)
  use the same type of terminal: J1 is at the top edge, marked DC IN, and J2 is at the bottom edge,
  marked OUT.
- **Make every connection with the supply off or the battery disconnected.** Connecting to a live
  terminal can cause arcing at the contacts.
- **Battery packs:** use a pack with a built-in battery management system (BMS) or low-voltage
  cut-off, and fit a 15 A fuse in the positive lead close to the battery. See
  [Using a 24 V battery](power.md#using-a-24-v-battery).
- **J2 supplies loads.** Do not use it to charge batteries.
- **Output reverse polarity protection** applies to loads connected to the board only through J2. If
  the load also shares a ground with the host, as a motor driver board does, check the polarity at
  J2 with particular care.
- **VLOGIC (J3 pin 2) must match the host's logic voltage:** 3.3 V for a Raspberry Pi, Pico, ESP32
  or 3.3 V Arduino, and 5 V only for a 5 V Arduino (Uno, Nano, Mega). The I²C lines are pulled up
  to VLOGIC, so 5 V on VLOGIC can damage a 3.3 V host.
- **Never connect the input supply or the output to J3.** J3 is for the host only.
- **Calibration and the Arduino examples switch the output on.** Calibration sets J2 to voltages up
  to 29 V and the Basic example to 12 V: disconnect any load that is not rated for these first.
- **Setpoint tolerance.** The output can differ from the setting by up to 0.8 V on a typical board,
  and by up to 1.7 V when every part tolerance adds up. If your load has a maximum voltage, keep the
  setting at least 1.7 V below it, or measure the output before connecting the load. See
  [Output accuracy](accuracy.md).
- **Wire gauge.** Use 16 AWG (1.5 mm²) or thicker wire for the input and 18 AWG (0.75 mm²) or
  thicker for the output, as short as practical.
- **Hot surfaces.** At full load the inductor and transistors near the centre of the board can
  become hot. Do not touch them during operation.
- **Airflow and enclosures.** If the board will run at maximum output for long periods, give it free
  airflow. In a plastic enclosure, particularly a 3D-printed one, use a material rated for at least
  115 °C. See [Mounting and enclosures](mounting.md).
- **Mount the board on standoffs** of at least 4 mm, away from metal surfaces, using the four M2.5 holes.
- **Do not use the board if it is damaged or wet, or if the fuse has opened.** A board that has lost
  power for no other apparent reason should be returned for repair or replacement.
