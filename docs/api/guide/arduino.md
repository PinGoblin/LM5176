# Arduino

The Arduino library `PinGoblin_LM5176` sets and switches Channel B from any Arduino board with I²C:
5 V boards such as the Uno, Nano and Mega, and 3.3 V boards such as the Nano 33, Uno R4 and ESP32.
It has the same functions as the Python library: every write is read back, EEPROM writes are
limited to one every 10 minutes, and faults switch Channel B off, are reported once and clear
automatically.

## Installation

1. Download [PinGoblin_LM5176-arduino.zip](../../downloads/PinGoblin_LM5176-arduino.zip).
2. In the Arduino IDE, choose **Sketch → Include Library → Add .ZIP Library…** and select the file.
3. Open **File → Examples → PinGoblin_LM5176 → Basic**.

## Wiring

| J3 pin | Signal | Arduino Uno / Nano | Arduino Mega | 3.3 V board |
|---|---|---|---|---|
| 1 | GND | GND | GND | GND |
| 2 | VLOGIC | 5V | 5V | 3.3V |
| 3 | SDA | A4 | 20 | SDA |
| 4 | SCL | A5 | 21 | SCL |
| 5 | EN_B | D7 | D7 | Any free pin |

EN_B can use any free digital pin; the examples use pin 7.

!!! warning "VLOGIC must match the board's logic voltage"
    Connect VLOGIC to 5V only on a 5 V Arduino. On a 3.3 V board, connect it to 3.3V: 5 V on
    VLOGIC puts 5 V on the board's SDA and SCL pins. On boards whose pins are 3.3 V only (ESP32,
    RP2040, SAMD, nRF52, STM32 and mbed boards), the library refuses a `vlogic` setting above 3.6 V.

To power the Arduino from the board, connect J4 pin 2 to its 5V pin and J4 pin 1 to GND. On an Uno
or Mega, disconnect J4 before plugging in the USB cable: see
[Powering the host from the board](../../guide/power.md#powering-the-host-from-the-board).

## Example

```cpp
#include <PinGoblin_LM5176.h>

LM5176PowerBoard board(7, 5.0);   // EN_B on pin 7, VLOGIC at 5.0 V

void setup() {
  Serial.begin(115200);
  board.setErrorStream(&Serial);  // each fault is printed once, with what to do
  board.begin();
  board.enable(12.0);             // Channel B on at 12 V
}

void loop() {
  board.poll();                   // checks the DAC and recovers from faults
  delay(2000);
}
```

The library includes two examples:

| Example | What it does |
|---|---|
| Basic | Switches Channel B on at 12 V and prints its state every 2 s |
| SerialControl | Sets the voltage and switches Channel B from the Serial Monitor |

## Setpoint accuracy on a 5 V Arduino

The DAC runs from VLOGIC, so the Channel B voltage scales with it. Pass the voltage actually on
VLOGIC as the second constructor argument. A 1 % error in that figure moves Channel B by the amount
in the last column of [Setpoint accuracy](accuracy.md): about 0.24 V at 6 V and 0.06 V at 24 V.

| VLOGIC source | VLOGIC range | Pass as `vlogic` | Channel B shift at 6 V | At 12 V | At 24 V |
|---|---|---|---|---|---|
| Channel A, from J4 | 5.02–5.19 V | `5.1` | ±0.4 V | ±0.3 V | ±0.1 V |
| A computer's USB port | 4.75–5.25 V | `5.0` | ±1.2 V | ±0.9 V | ±0.3 V |

These add to the part tolerances in [Setpoint accuracy](accuracy.md). For the best accuracy, power
the Arduino from J4, measure its 5V pin, and pass the measured value.

## Reference

### `LM5176PowerBoard(int enPin, float vlogic, TwoWire &wire = Wire, uint8_t address = 0x60)`

| Argument | Meaning |
|---|---|
| `enPin` | The pin wired to EN_B (J3 pin 5). `-1` if not wired: Channel B then cannot be switched on |
| `vlogic` | The voltage on VLOGIC (J3 pin 2), 3.0–5.5 V: `5.0` on a 5 V Arduino, `3.3` on a 3.3 V board |
| `wire` | The I²C bus. Default `Wire` |
| `address` | DAC address. `0x60` on this board |

### Functions

| Function | Returns | Description |
|---|---|---|
| `begin(bool startWire = true)` | `bool` | Drives EN_B low, starts `Wire` and checks the DAC. Pass `false` if your sketch has already started `Wire` itself, for example with custom pins on an ESP32. Called automatically on first use if the sketch does not call it |
| `setVoltage(float volts, LM5176Save save = LM5176_SAVE_AUTO)` | `bool` | Sets Channel B to 6.0–30.0 V, with Channel B on or off. `false` if the value is out of range (nothing changes) or on a fault |
| `enable()` / `enable(float volts)` | `bool` | Switches Channel B on, optionally setting the voltage first. Channel B is switched on only if the DAC answers and holds a setpoint of 6–30 V |
| `disable()` | — | Switches Channel B off |
| `poll()` | `LM5176Fault` | Checks the DAC, recovers from faults and writes the EEPROM when due. Call every 1–5 s |
| `save()` | `bool` | Stores the setpoint in the DAC's EEPROM now, if it has changed. `true` if a write was made |
| `readDac(LM5176DacStatus &out)` | `bool` | Reads the DAC directly |
| `setpoint()` | `float` | Setpoint (V), nominal, as last written to the DAC |
| `savedSetpoint()` | `float` | Setpoint stored in the EEPROM (V): Channel B's voltage after the next power-up |
| `enabled()` | `bool` | `true` after `enable()`, until `disable()` |
| `outputOn()` | `bool` | `true` while EN_B is high. A fault holds it low even while `enabled()` is `true` |
| `eepromPending()` | `bool` | The setpoint has changed since the last EEPROM write |
| `fault()` | `LM5176Fault` | The active fault |
| `lastError()` | `LM5176Fault` | The result of the last call that failed, including `LM5176_CONFIG` |
| `lastErrorMessage()` | text | The cause and action for the last error, for `Serial.println()` |
| `setErrorStream(Print *out)` | — | Prints each new fault once, with its cause and action, to `out` (for example `&Serial`) |
| `codeForVoltage(volts, vlogic)` / `voltageForCode(code, vlogic)` | | Conversions between volts and DAC codes (static) |

### Save options

| Value | The new setpoint is stored in EEPROM |
|---|---|
| `LM5176_SAVE_AUTO` | Now, if the last EEPROM write was at least 10 minutes ago; otherwise later, by `poll()` |
| `LM5176_SAVE_NOW` | Now. Each write uses one of the EEPROM's 1 million write cycles |
| `LM5176_SAVE_LATER` | Later, by `poll()` or `save()` |

### Faults

| Fault | Cause | Channel B |
|---|---|---|
| `LM5176_OK` | No fault | — |
| `LM5176_DAC_NOT_FOUND` | The DAC does not answer: VLOGIC, SDA or SCL not connected | Held off; restored automatically when the DAC answers |
| `LM5176_DAC_STATE` | The DAC does not hold the setpoint and rewriting it failed | Held off; restored automatically |
| `LM5176_EEPROM_WRITE` | The setpoint could not be stored for the next power-up | Keeps running; the write is retried after 10 minutes |
| `LM5176_CONFIG` | A value the library cannot use: a setpoint outside 6–30 V, `vlogic` outside its range, no EN_B pin, or no setpoint on a new board | Unchanged |

Each fault is printed once to the error stream. When the cause has gone, `poll()` restores the
setpoint and switches Channel B back on if it was enabled; the sketch needs no recovery code.

### Differences from the Python library

- **Errors** are return values (`false`, `lastError()`) and printed messages, not exceptions.
- **No restore at start-up.** An Arduino sketch starts from `setup()` after every reset, so it
  calls `enable()` itself. The voltage it last stored is still in the DAC's EEPROM and is shown by
  `savedSetpoint()`.
- **`vlogic`** accepts 3.0–5.5 V (3.0–3.6 V on 3.3 V-only boards).
