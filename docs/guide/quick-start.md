# Quick start

Wire the host and the load first, and connect the adapter last.

1. With everything unpowered, connect J3 to the host. Pin 1 (square pad) is the pin nearest the
    bottom edge of the board:

    ![Pinout of J3 and J4](../images/pinout-headers.png){ width="520" }

    | J3 pin | Signal | Raspberry Pi | Pico | Arduino Uno / Nano |
    |---|---|---|---|---|
    | 1 | GND | pin 6 (GND) | GND | GND |
    | 2 | VLOGIC | pin 1 (3V3) | 3V3(OUT) | 5V |
    | 3 | SDA | pin 3 (GPIO2) | GP4 | A4 |
    | 4 | SCL | pin 5 (GPIO3) | GP5 | A5 |
    | 5 | EN_B | pin 11 (GPIO17) | GP6 | D7 |

    To power the host from the board as well, connect J4 pin 2 (5V) to its 5V input and J4 pin 1
    (GND) to GND: see [Powering the host from the board](power.md#powering-the-host-from-the-board).
    Other hosts are listed in [Connectors](connectors.md).

2. Connect J2 to your load with an XT30 lead: the "+" contact is positive.
3. Plug the 12 V or 24 V adapter into J1 and switch it on. The 5V LED (D2) lights. Channel B stays off.
4. Install the library: see [Installing the software](installation.md).
5. Switch Channel B on at the voltage your load needs, for example 24 V. The CH B LED (D3) lights and the display shows the setting, for example `24`.

    === "Raspberry Pi"

        ```python
        import time
        from pingoblin_lm5176 import PowerBoard

        board = PowerBoard(en_pin=17)
        board.enable(24.0)              # Channel B on at 24 V
        while True:
            board.poll()                # checks the setpoint DAC and recovers from faults
            time.sleep(1)
        ```

    === "MicroPython (Pico)"

        ```python
        import time
        from machine import I2C, Pin
        from pingoblin_lm5176 import PowerBoard

        board = PowerBoard(I2C(0, sda=Pin(4), scl=Pin(5), freq=400000), en_pin=6)
        board.enable(24.0)              # Channel B on at 24 V
        while True:
            board.poll()                # checks the setpoint DAC and recovers from faults
            time.sleep(1)
        ```

    === "Arduino"

        ```cpp
        #include <PinGoblin_LM5176.h>

        LM5176PowerBoard board(7, 5.0);   // EN_B on pin 7, VLOGIC at 5.0 V

        void setup() {
          Serial.begin(115200);
          board.setErrorStream(&Serial);  // each fault is printed once, with what to do
          board.begin();
          board.enable(24.0);             // Channel B on at 24 V
        }

        void loop() {
          board.poll();                   // checks the setpoint DAC and recovers from faults
          delay(1000);
        }
        ```

Channel B stays on while the program runs. The board remembers the voltage for the next power-up.

- **Raspberry Pi:** Channel B goes off when the program stops. To keep Channel B on
  whenever the Pi is running, set the program up as a service: see
  [Running as a service](../api/guide/service.md). The library switches Channel B back on at its
  last voltage when the program starts again.
- **MicroPython:** save the program as `main.py` so it runs at power-up.
- **Arduino:** the sketch runs at every power-up and reset.

For a Channel B voltage accurate to about ±0.06 V, continue with
[Calibrating Channel B](calibration.md) (optional).
