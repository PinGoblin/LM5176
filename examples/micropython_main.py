"""Channel B at 12 V from a Raspberry Pi Pico (MicroPython). Save on the board as main.py.

Wiring (J3): pin 1 5V to VSYS (optional: powers the Pico), pin 2 GND, pin 3 VLOGIC to
3V3(OUT), pin 4 SDA to GP4, pin 5 SCL to GP5, pin 6 EN_B to GP6.

If Channel B was on when the Pico last stopped, PowerBoard() switches it back on at its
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
    time.sleep(2)
