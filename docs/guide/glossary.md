# Glossary

| Term | Meaning |
|---|---|
| ADDR jumper | Solder jumper (JP1) on the front of the board that sets the I²C addresses: 0x60 and 0x5A open, 0x61 and 0x5B bridged |
| Buck-boost converter | A converter that can make an output voltage lower than, equal to or higher than its input |
| Channel A | The fixed 5.1 V output on J4 pin 2, for the host |
| Channel B | The host-set 6–30 V, 5 A output on J2, for your load |
| DAC | Digital-to-analogue converter. The MCP4725 on this board sets Channel B's voltage |
| EEPROM | Memory that keeps its contents without power. The DAC stores Channel B's voltage in it |
| EN_B | The host's on/off signal for Channel B (J3 pin 5) |
| I²C | The two-wire bus (SDA, SCL) the host uses to set the voltage |
| Ideal diode | A transistor circuit that lets current flow one way only, with much less loss than a diode |
| Setpoint | The Channel B voltage the host asks for |
| Setpoint display | The two-digit display that shows the setpoint while Channel B is on |
| TVS | Transient voltage suppressor: absorbs short voltage spikes on the input |
| VLOGIC | The host's logic supply (3.3 V, or 5 V on a 5 V Arduino), connected to J3 pin 2 |
| XT30 | A two-pin power connector, common on batteries and motor controllers |
