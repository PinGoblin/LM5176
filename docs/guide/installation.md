# Installing the software

The board is controlled by a library on the host. Install the one for your host:

| Host | Library | Language |
|---|---|---|
| Raspberry Pi | `pingoblin_lm5176` | Python 3.8 or later |
| Raspberry Pi Pico, ESP32 and other MicroPython boards | `pingoblin_lm5176` | MicroPython |
| Arduino Uno, Nano, Mega, Nano 33, ESP32 and other Arduino boards, 5 V or 3.3 V | `PinGoblin_LM5176` | Arduino (C++) |

The Python and MicroPython library is one code base. The Arduino library has the same functions;
see [Programming concepts](../api/guide/concepts.md).

The check at the end of each tab needs J3 connected to the host and the host running: see
[Quick start](quick-start.md), steps 1 and 2. The board's setpoint DAC is powered from the host
through VLOGIC (J3 pin 2), so the Raspberry Pi and MicroPython checks work with or without the
adapter. The Arduino check switches Channel B on, so it needs the adapter plugged in and nothing
connected to J2.

=== "Raspberry Pi"

    1. Enable I²C: run `sudo raspi-config` and choose **Interface Options → I2C**, or add
       `dtparam=i2c_arm=on` to `/boot/firmware/config.txt` and reboot.
    2. Give your user access to I²C and the GPIOs, then log out and back in:

        ```sh
        sudo usermod -aG i2c,gpio $USER
        ```

    3. Install the library:

        ```sh
        sudo pip install --break-system-packages git+https://github.com/PinGoblin/LM5176
        ```

        To install a particular release, add its tag: `git+https://github.com/PinGoblin/LM5176@v0.1.0`.
        The library uses gpiozero for EN_B, which Raspberry Pi OS includes. On other Linux systems,
        install it with `sudo apt install python3-gpiozero`.

    4. Check that the Pi can see the board's DAC at 0x60:

        ```sh
        i2cdetect -y 1
        ```

        The address **60** appears in the table. If it does not, check that VLOGIC (J3 pin 2) is
        connected to the Pi's 3.3 V pin: the DAC is powered from it. The display, at **5a**,
        appears only while Channel B is on.

=== "MicroPython (Pico, ESP32)"

    1. Install the library's `.py` files from GitHub into `/lib` on the board:

        ```sh
        mpremote mip install github:PinGoblin/LM5176/micropython            # latest
        mpremote mip install github:PinGoblin/LM5176/micropython@v0.1.0     # a release
        ```

    2. Check that the board can see the DAC at 0x60 (Pico pins shown):

        ```python
        from machine import I2C, Pin
        print([hex(a) for a in I2C(0, sda=Pin(4), scl=Pin(5)).scan()])    # includes 0x60
        ```

    !!! tip "Precompiled files use less RAM"
        Compile the library to `.mpy` files on your computer and copy those instead. Use an
        `mpy-cross` version that matches the board's MicroPython version:

        ```sh
        pip install mpy-cross
        mkdir -p mpy/pingoblin_lm5176
        for f in pingoblin_lm5176/*.py; do mpy-cross -o mpy/pingoblin_lm5176/$(basename $f .py).mpy $f; done
        mpremote cp -r mpy/pingoblin_lm5176 :
        ```

=== "Arduino"

    1. Download [PinGoblin_LM5176-arduino.zip](../downloads/PinGoblin_LM5176-arduino.zip).
    2. In the Arduino IDE, choose **Sketch → Include Library → Add .ZIP Library…** and select the
       file.
    3. With the adapter plugged in and nothing connected to J2, open
       **File → Examples → PinGoblin_LM5176 → Basic**, upload it, and open the Serial Monitor at
       115200 baud. It reports `Channel B on at 12.00 V`, and the display shows `12`. Unplug the
       adapter before connecting a load to J2. If it reports that the setpoint DAC is
       not answering, check VLOGIC (J3 pin 2) and SDA and SCL (J3 pins 3 and 4).

    The library works on 5 V and 3.3 V boards. Set its `vlogic` argument to the voltage on VLOGIC:
    `5.0` on a 5 V Arduino, `3.3` on a 3.3 V board.
