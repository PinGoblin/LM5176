"""Switch the output channel on at a set voltage and report its status (Raspberry Pi).

Wiring (J3): pin 1 GND, pin 2 VLOGIC to the Pi's 3.3 V, pin 3 SDA (GPIO2), pin 4 SCL (GPIO3),
pin 5 (enable) to GPIO17. 2 Channel board only, optional (J4): pin 1 GND, pin 2 5V to Pi pin 2.

    python3 pi_basic.py --volts 12          # Output channel on at 12 V for 10 s
    python3 pi_basic.py --off               # switch the output channel off and keep it off
    python3 pi_basic.py --mock              # run without hardware
"""

import argparse
import time

from pingoblin_lm5176 import PowerBoard, LM5176Error


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--volts", type=float, default=12.0, help="Output voltage, 6-30 V (default 12)")
    ap.add_argument("--en-pin", type=int, default=17, help="GPIO wired to the board's enable pin, J3 pin 5 (default 17)")
    ap.add_argument("--seconds", type=float, default=10.0, help="how long to keep the output channel on (default 10)")
    ap.add_argument("--off", action="store_true", help="switch the output channel off and exit")
    ap.add_argument("--mock", action="store_true", help="use the simulated board")
    args = ap.parse_args()

    if args.mock:
        from pingoblin_lm5176.mock import MockI2C, MockPin
        board = PowerBoard(MockI2C(), en_pin=MockPin())
        args.seconds = min(args.seconds, 0.2)
    else:
        board = PowerBoard(en_pin=args.en_pin)

    with board:
        if args.off:
            board.disable()
            print("Output channel off")
            return
        if board.restored:
            print("Output channel restored at %.2f V" % board.setpoint)
        board.enable(args.volts)
        print("Output channel on at %.2f V" % board.setpoint)
        end = time.monotonic() + args.seconds
        while time.monotonic() < end:
            try:
                print(board.poll())
            except LM5176Error as e:
                print("Fault:", e)
            time.sleep(min(1.0, args.seconds))
    print("Program ended: the output channel is off until a program creates PowerBoard again")


if __name__ == "__main__":
    main()
