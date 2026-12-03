# Glossary

| Term | Meaning |
|---|---|
| Buck-boost converter | A converter that can make an output voltage lower than, equal to or higher than its input |
| Channel A | The fixed 5.1 V output on J3 pin 1, for the host |
| Channel B | The host-set 6–30 V output on J2, for the motor board |
| DAC | Digital-to-analogue converter. The MCP4725 on this board sets Channel B's voltage |
| EEPROM | Memory that keeps its contents without power. The DAC stores Channel B's voltage in it |
| EN_B | The host's on/off signal for Channel B (J3 pin 6) |
| Hiccup mode | After a short circuit the converter stops, waits, and tries again, until the short is removed |
| I²C | The two-wire bus (SDA, SCL) the host uses to set the voltage |
| Ideal diode | A transistor circuit that lets current flow one way only, with much less loss than a diode |
| Setpoint | The Channel B voltage the host asks for |
| TVS | Transient voltage suppressor: absorbs short voltage spikes on the input |
| VLOGIC | The host's 3.3 V logic supply, connected to J3 pin 3 |
| XT30 | A two-pin power connector rated for about 30 A, common on batteries and motor controllers |
