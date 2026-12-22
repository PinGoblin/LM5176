# Important safety information

Read these before connecting power to the PinGoblin 2 Channel DC to DC Converter.

!!! danger "Use only a regulated 12 V or 24 V DC adapter"
    The input is designed for 12 V and 24 V adapters (11.4–25.2 V). A supply above about 26 V, a
    supply trimmed up to 28–29 V, or a 24 V battery system while it is charging can damage the surge
    suppressor and open the fuse. The fuse is not user-serviceable.

- **VLOGIC (J3 pin 2) must match the host's logic voltage:** 3.3 V for a Raspberry Pi, Pico, ESP32
  or 3.3 V Arduino, and 5 V only for a 5 V Arduino (Uno, Nano, Mega). The I²C lines are pulled up
  to VLOGIC, so 5 V on VLOGIC can damage a 3.3 V host.
- **Never connect Channel B or the adapter to J3 or J4.** J3 and J4 are for the host only.
- **Connect the load wires to J2 before switching the supply on**, and switch the supply off before
  disconnecting them. Connecting to a live output can cause arcing at the contacts.
- **Calibration and the Arduino examples switch Channel B on.** Calibration sets J2 to voltages up
  to 29 V and the Basic example to 12 V: disconnect any load that is not rated for these first.
- **Setpoint tolerance.** The Channel B output can differ from the setting by up to 0.8 V on a
  typical board, and by up to 1.7 V when every part tolerance adds up. If your load has a maximum
  voltage, keep the setting at least 1.7 V below it, or measure the output before connecting the
  load. See [Channel B accuracy](accuracy.md).
- **Wire gauge.** Use 18 AWG (0.75 mm²) or thicker wire for Channel B (5 A), as short as practical.
- **Hot surfaces.** At full load the inductor and transistors near the centre of the board can
  become hot. Do not touch them during operation.
- **Airflow and enclosures.** If the board will run at maximum output for long periods, give it free
  airflow. In a plastic enclosure, particularly a 3D-printed one, use a material rated for at least
  110 °C. See [Mounting and enclosures](mounting.md).
- **Mount the board on standoffs** of at least 4 mm, away from metal surfaces, using the four M2.5 holes.
- **Do not use the board if it is damaged or wet, or if the fuse has opened.** A board that has lost
  power for no other apparent reason should be returned for repair or replacement.
