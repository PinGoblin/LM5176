"""Keep the output channel on as a fixed supply, and recover from faults (Raspberry Pi).

Run it as a service (see the Installation page). It sets the output channel once, switches it on
and calls poll() every 2 s. If VLOGIC or the I2C wires come loose, the output channel is switched
off at once and comes back on by itself when they are reconnected.

    python3 supply_service.py --volts 24
    python3 supply_service.py --mock
"""

import argparse
import time

from pingoblin_lm5176 import PowerBoard, LM5176Error


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--volts", type=float, default=24.0, help="Output voltage, 6-30 V (default 24)")
    ap.add_argument("--en-pin", type=int, default=17, help="GPIO wired to the board's enable pin, J3 pin 5 (default 17)")
    ap.add_argument("--interval", type=float, default=1.0, help="seconds between checks (default 1)")
    ap.add_argument("--mock", action="store_true", help="use the simulated board and stop after a few checks")
    args = ap.parse_args()

    if args.mock:
        from pingoblin_lm5176.mock import MockI2C, MockPin
        board = PowerBoard(MockI2C(), en_pin=MockPin())
        checks, args.interval = 3, 0.01
    else:
        board = PowerBoard(en_pin=args.en_pin)
        checks = None

    with board:
        board.enable(args.volts)
        print("Output channel on at %.2f V" % board.setpoint, flush=True)
        n = 0
        while checks is None or n < checks:
            try:
                s = board.poll()
                if s.fault:
                    print("Waiting for recovery:", s.fault, flush=True)
            except LM5176Error as e:
                print("Fault:", e, flush=True)
            time.sleep(args.interval)
            n += 1


if __name__ == "__main__":
    main()
