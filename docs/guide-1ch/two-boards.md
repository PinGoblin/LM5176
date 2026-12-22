# Using two boards

Two converter boards can share one host and one I²C bus, for example to supply two loads at different
voltages. Each board needs its own EN_A pin. A 1 Channel and a 2 Channel DC to DC Converter can also
share a bus in this way.

## Setting the second board's address

Each board's setpoint DAC and display answer at I²C addresses chosen by the **ADDR** solder
jumper: see [ADDR: I²C address jumper](connectors.md#addr-i2c-address-jumper).

| ADDR jumper | Setpoint DAC | Display |
|---|---|---|
| Open (as supplied) | 0x60 | 0x5A |
| Bridged with solder | 0x61 | 0x5B |

The library uses the display address that matches the `address` you give it.

Leave the first board as supplied. On the second board, bridge the two JP1 pads with a small blob
of solder. To return a board to 0x60, remove the solder with desoldering braid.

## Wiring

| Connection | First board (0x60) | Second board (0x61) |
|---|---|---|
| J3 pin 1 GND | Host GND | Host GND |
| J3 pin 2 VLOGIC | Host logic supply | Host logic supply |
| J3 pin 3 SDA | Host SDA | Host SDA (same pin) |
| J3 pin 4 SCL | Host SCL | Host SCL (same pin) |
| J3 pin 5 EN_A | A free GPIO, for example GPIO17 | A different free GPIO, for example GPIO27 |
| J1 | 12–30 V supply | The same supply, if it is rated for both boards, or its own |
| J2 | Its own load | Its own load |

- Connect each output to its own load, with its own "+" and "−" wires. Do not join two outputs to
  share a load.
- Both boards may share one EN_A GPIO if both outputs are always switched together.

## Program

=== "Raspberry Pi"

    ```python
    import time
    from pingoblin_lm5176 import PowerBoard

    front = PowerBoard(en_pin=17)                  # ADDR open: 0x60
    rear = PowerBoard(en_pin=27, address=0x61)     # ADDR bridged: 0x61
    front.enable(24.0)
    rear.enable(12.0)
    while True:
        front.poll()
        rear.poll()
        time.sleep(1)
    ```

    Each board keeps its own on/off record, so each is restored separately when the program
    starts again.

=== "Arduino"

    ```cpp
    #include <PinGoblin_LM5176.h>

    LM5176PowerBoard front(7, 5.0);                    // ADDR open: 0x60
    LM5176PowerBoard rear(8, 5.0, Wire, 0x61);         // ADDR bridged: 0x61

    void setup() {
      Serial.begin(115200);
      front.setErrorStream(&Serial);
      rear.setErrorStream(&Serial);
      front.begin();
      rear.begin();
      front.enable(24.0);
      rear.enable(12.0);
    }

    void loop() {
      front.poll();
      rear.poll();
      delay(1000);
    }
    ```

If a board's ADDR jumper does not match the address in the program, the library reports that the
DAC answers at the other address and names the ADDR jumper. That board's output stays off.

## Limits

- **Two boards per I²C bus.** For more, use a second bus: the Pico and ESP32 each have two, an
  Arduino Mega or Due has `Wire1`, and a Raspberry Pi can add one with `dtoverlay=i2c-gpio`.
- **Bus pull-ups.** Each board adds 10 kΩ pull-ups on SDA and SCL. A Raspberry Pi bus takes up to
  four such boards in total, for example two converter boards and two PinGoblin ADS1115 boards. Without
  host pull-ups (ESP32, Pico, Arduino), run the bus at 100 kHz.
