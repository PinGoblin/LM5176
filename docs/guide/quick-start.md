# Quick start

Wire the host and the motor board first, and connect the adapter last. These steps use a Raspberry Pi;
for an Arduino, see [Arduino](../api/guide/arduino.md).

1. With everything unpowered, connect J3 to the host (Raspberry Pi shown). Pin 1 (square pad) is the
    pin nearest the bottom edge of the board:

    | J3 pin | Signal | Raspberry Pi |
    |---|---|---|
    | 1 | GND | pin 6 (GND) |
    | 2 | VLOGIC | pin 1 (3V3) |
    | 3 | SDA | pin 3 (GPIO2) |
    | 4 | SCL | pin 5 (GPIO3) |
    | 5 | EN_B | pin 11 (GPIO17) |

    To power the Pi from the board as well, connect J4 pin 2 (5V) to Pi pin 2 (5V) and J4 pin 1
    (GND) to Pi pin 9 (GND). See [Connectors](connectors.md) for the Pico and ESP32.

2. Connect J2 to the motor board's XT30 input with an XT30 lead.
3. Plug the 12 V or 24 V adapter into J1 and switch it on. The 5V LED (D2) lights. Channel B stays off.
4. On the Pi, enable I²C (`sudo raspi-config`, **Interface Options → I2C**) and install the library:

    ```sh
    sudo pip install --break-system-packages git+https://github.com/PinGoblin/LM5176
    ```

5. Check that the Pi sees the board: `i2cdetect -y 1` shows **60**.
6. Switch Channel B on at the voltage your fans need, for example 24 V:

    ```python
    import time
    from pingoblin_lm5176 import PowerBoard

    board = PowerBoard(en_pin=17)
    board.enable(24.0)              # Channel B on at 24 V: the CH B LED (D3) lights
    while True:
        board.poll()                # checks the setpoint DAC and recovers from faults
        time.sleep(2)
    ```

Channel B stays on while this program runs and goes off when it stops. To keep the motor board
powered whenever the Pi is running, set the program up as a service: see
[Running as a service](../api/guide/service.md). The board remembers the voltage, and the library
switches Channel B back on at that voltage when the program starts again.

For MicroPython, see [Installation](../api/guide/install.md#micropython).
