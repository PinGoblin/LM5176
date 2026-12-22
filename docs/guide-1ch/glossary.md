# Glossary

| Term | Meaning |
|---|---|
| ADDR jumper | Solder jumper (JP1) on the front of the board that sets the I²C addresses: 0x60 and 0x5A open, 0x61 and 0x5B bridged |
| BMS | Battery management system: protects a battery pack from over-charge and over-discharge |
| Buck-boost converter | A converter that can make an output voltage lower than, equal to or higher than its input |
| DAC | Digital-to-analogue converter. The MCP4725 on this board sets the output voltage |
| EEPROM | Memory that keeps its contents without power. The DAC stores the output voltage in it |
| EN_A | The host's on/off signal for the output (J3 pin 5) |
| I²C | The two-wire bus (SDA, SCL) the host uses to set the voltage |
| Ideal diode | A transistor circuit that lets current flow one way only, with much less loss than a diode |
| Setpoint | The output voltage the host asks for |
| Setpoint display | The two-digit display that shows the setpoint while the output is on |
| TVS | Transient voltage suppressor: absorbs short voltage spikes on the input |
| VLOGIC | The host's logic supply (3.3 V, or 5 V on a 5 V Arduino), connected to J3 pin 2 |
