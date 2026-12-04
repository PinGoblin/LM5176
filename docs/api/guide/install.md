# Installation

## Raspberry Pi

1. Enable I²C: Run `sudo raspi-config` and choose **Interface Options → I2C**, or add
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

    If 0x60 is missing, check that VLOGIC (J3 pin 2) is connected to the Pi's 3.3 V: the DAC is
    powered from it. See [Wiring](wiring.md).

## MicroPython

Install the `.py` files from GitHub into `/lib` on the board:

```sh
mpremote mip install github:PinGoblin/LM5176/micropython            # latest
mpremote mip install github:PinGoblin/LM5176/micropython@v0.1.0     # a release
```

Then create a `PowerBoard` with your board's I²C pins and the GPIO wired to EN_B, for example on a
Raspberry Pi Pico:

```python
from machine import I2C, Pin
from pingoblin_lm5176 import PowerBoard

board = PowerBoard(I2C(0, sda=Pin(4), scl=Pin(5), freq=400000), en_pin=6)
board.enable(24.0)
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
