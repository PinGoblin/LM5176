# Quick start

Connect the host first and the load last, with the input supply off whenever you connect or
disconnect anything.

1. With the input supply off and nothing connected to J2, connect J3 to the host. Pin 1 (square
    pad) is the pin nearest the bottom edge of the board:

    ![Pinout of J3](../images/1ch/pinout-headers.png){ width="520" }

    | J3 pin | Signal | Raspberry Pi | Pico | Arduino Uno / Nano |
    |---|---|---|---|---|
    | 1 | GND | pin 6 (GND) | GND | GND |
    | 2 | VLOGIC | pin 1 (3V3) | 3V3(OUT) | 5V |
    | 3 | SDA | pin 3 (GPIO2) | GP4 | A4 |
    | 4 | SCL | pin 5 (GPIO3) | GP5 | A5 |
    | 5 | EN_A | pin 11 (GPIO17) | GP6 | D7 |

    Other hosts are listed in [Connectors](connectors.md).

2. Connect your supply or battery to J1 with 16 AWG or thicker wire: "+" to the contact marked "+"
    and negative to the contact marked "−". See [Powering the board](power.md).
3. Power the host from its own supply, then switch the input supply on. The PWR LED (D2) lights. The
    output stays off.
4. Install the software and check that the host finds the board: see
    [Installing the software](installation.md).
5. **Optional:** calibrate the output now, while nothing is connected to J2: see
    [Calibrating the output](calibration.md). Calibration switches J2 on at up to 29 V.
6. Switch the input supply off, connect your load to J2 with 18 AWG or thicker wire, check "+" and
    "−", then switch the supply back on.
7. Switch the output on at the voltage your load needs, for example 24 V. The OUT LED (D3) lights and
    the display shows the setting, for example `24`.

    === "Raspberry Pi"

        ```python
        import time
        from pingoblin_lm5176 import PowerBoard

        board = PowerBoard(en_pin=17)
        board.enable(24.0)              # output on at 24 V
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
        board.enable(24.0)              # output on at 24 V
        while True:
            board.poll()                # checks the setpoint DAC and recovers from faults
            time.sleep(1)
        ```

    === "Arduino"

        ```cpp
        #include <PinGoblin_LM5176.h>

        LM5176PowerBoard board(7, 5.0);   // EN_A on pin 7, VLOGIC at 5.0 V

        void setup() {
          Serial.begin(115200);
          board.setErrorStream(&Serial);  // each fault is printed once, with what to do
          board.begin();
          board.enable(24.0);             // output on at 24 V
        }

        void loop() {
          board.poll();                   // checks the setpoint DAC and recovers from faults
          delay(1000);
        }
        ```

The output stays on while the program runs. The board remembers the voltage for the next power-up.

- **Raspberry Pi:** the output goes off when the program stops. To keep it on
  whenever the Pi is running, set the program up as a service: see
  [Running as a service](../api/guide/service.md). The library switches the output back on at its
  last voltage when the program starts again.
- **MicroPython:** save the program as `main.py` so it runs at power-up.
- **Arduino:** the sketch runs at every power-up and reset.

To calibrate later, disconnect the load from J2 first, with the input supply off: see
[Calibrating the output](calibration.md).
