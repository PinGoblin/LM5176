"""Output channel at 12 V from a Raspberry Pi Pico (MicroPython). Save on the board as main.py.

Wiring (J3): pin 1 GND, pin 2 VLOGIC to 3V3(OUT), pin 3 SDA to GP4, pin 4 SCL to GP5,
pin 5 (enable) to GP6. 2 Channel board only, optional (J4, powers the Pico): pin 1 GND, pin 2 5V to VSYS.

If the output channel was on when the Pico last stopped, PowerBoard() switches it back on at its
last voltage straight away.
"""

import time
from machine import I2C, Pin
from pingoblin_lm5176 import PowerBoard, LM5176Error

board = PowerBoard(I2C(0, sda=Pin(4), scl=Pin(5), freq=400000), en_pin=6)
if not board.enabled:
    board.enable(12.0)

while True:
    try:
        print(board.poll())
    except LM5176Error as e:
        print("Fault:", e)
    time.sleep(1)
