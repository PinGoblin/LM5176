"""This module checks the board's I²C connection and prints a report to send to PinGoblin support.

It never switches the output channel on and never changes its voltage: it only reads the setpoint DAC
and rewrites the code the DAC already holds. Stop any other program that is using the board
before running it, or use `--read-only`, which writes nothing.

```
python3 -m pingoblin_lm5176.diagnose            # Raspberry Pi; add --address 0x61 if ADDR is bridged
```

On MicroPython (in the REPL):

```python
from machine import I2C, Pin
from pingoblin_lm5176.diagnose import run

run(I2C(0, sda=Pin(4), scl=Pin(5), freq=400000))
```

The report checks, in order:

1. **Address conflict:** the bus is scanned with the board's J3 lead unplugged and again
   with it plugged in. Anything at 0x60 or 0x61 with the board unplugged is another device
   using the board's address.
2. **The DAC:** it answers at the expected address, its status bits are valid and it is not
   in a power-down mode.
3. **Read-back:** for 30 seconds, the code the DAC holds is rewritten and read back ten times
   a second. Every mismatch and every failed transfer is counted. With `--read-only`, the DAC
   is only read, so it can run while another program runs the output channel with the load.
4. **Host:** on a Raspberry Pi, under-voltage, and whether the `lm5176-supply` service is
   running.
"""

import sys
import time

from .bus import DACNotFoundError
from .mcp4725 import ADDRESS, ADDRESS_ALT, DacStatus
from ._compat import MICROPYTHON

DURATION_S = 30
"""Length of the read-back test (s)."""

INTERVAL_S = 0.1
"""Time between read-back checks (s)."""

KNOWN_DEVICES = {
    0x5A: "PinGoblin setpoint display (answers only while the output channel is on)",
    0x5B: "PinGoblin setpoint display, ADDR bridged (answers only while the output channel is on)",
    0x60: "MCP4725 DAC (PinGoblin setpoint), Si5351 clock generator or ATECC608 crypto chip",
    0x61: "MCP4725 DAC (PinGoblin setpoint, ADDR bridged) or Si5351 clock generator",
    0x62: "MCP4725 DAC breakout",
    0x63: "MCP4725 DAC breakout",
}
"""Devices commonly found at the addresses that matter to this board."""


class Report:
    """The result of [`run()`][pingoblin_lm5176.diagnose.run].

    Attributes:
        lines (list): The report, one line per item, as printed.
        findings (list): Problems found, as `(cause, action)` pairs, most likely first.
        ok (bool): No problem found.
    """

    def __init__(self):
        self.lines = []
        self.findings = []

    @property
    def ok(self):
        return not self.findings

    def text(self):
        """The report as one string, ready to paste into an email."""
        return "\n".join(self.lines) + "\n"


def _hexlist(addrs):
    return ", ".join("0x%02X" % a for a in sorted(addrs)) or "none"


def _host():
    if MICROPYTHON:
        return "MicroPython %s on %s" % (".".join(str(v) for v in sys.implementation.version[:3]),
                                         getattr(sys, "platform", "?"))
    model = ""
    try:
        with open("/proc/device-tree/model") as f:
            model = f.read().strip("\x00\n ")
    except OSError:
        pass
    return "%s, Python %s" % (model or sys.platform, sys.version.split()[0])


def _command(args):
    """Output of a command, or None if it cannot be run (not a Raspberry Pi, not installed)."""
    if MICROPYTHON:
        return None
    try:
        import subprocess
        r = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=5)
        return r.stdout.decode(errors="replace").strip()
    except Exception:                                   # missing tool, timeout
        return None


def _scan(i2c):
    try:
        return set(i2c.scan())
    except OSError:
        return None


def _now():
    return time.ticks_ms() / 1000.0 if hasattr(time, "ticks_ms") else time.monotonic()


def run(i2c=None, address=ADDRESS, read=None, write=print, duration_s=DURATION_S, bus=1, unplug=True,
        host_checks=True, read_only=False, sleep=time.sleep):
    """Check the board and print a report for PinGoblin support.

    Args:
        i2c: Bus object (`machine.I2C` on MicroPython). On Linux, `None` opens `/dev/i2c-<bus>`.
        address: The board's DAC address: 0x60, or 0x61 with the ADDR jumper bridged.
        read: Function that shows a prompt and returns the typed text (default `input`).
        write: Function that prints a line (default `print`).
        duration_s: Length of the read-back test (s).
        bus: I²C bus number (Linux only).
        unplug: Ask the customer to unplug and replug the board for the address-conflict check.
        host_checks: Check the Raspberry Pi's under-voltage flags and the supply service.
        read_only: Never write to the DAC: only read it. Use this while another program is
            running the output channel with the load, to catch faults that appear only under load. A read
            that differs from the reads either side of it counts as a glitch; a lasting change is
            the other program setting a new voltage.
        sleep: Function that waits a number of seconds.

    Returns:
        A [`Report`][pingoblin_lm5176.diagnose.Report].

    Example:
        ```python
        from pingoblin_lm5176.diagnose import run

        report = run(i2c, unplug=False, duration_s=1)
        print(report.ok)                               # True
        ```
    """
    from . import __version__
    if read is None:
        read = input
    own = i2c is None
    if own:
        from .bus import open_bus
        i2c = open_bus(bus)
    rep = Report()
    if read_only:
        unplug = False                  # unplugging J3 would stop the program that is running the output channel

    def out(line=""):
        rep.lines.append(line)
        write(line)

    def find(cause, action):
        rep.findings.append((cause, action))

    try:
        out("PinGoblin LM5176 diagnostic report")
        out("Library %s; %s; board address 0x%02X" % (__version__, _host(), address))
        t = time.localtime()
        out("Date %04d-%02d-%02d %02d:%02d" % t[:5])
        out("")

        # 1. address conflict
        plugged = _scan(i2c)
        unplugged = None
        if unplug:
            write("")
            write("Step 1 of 2: checking for other devices at the board's address.")
            text = read("Unplug the lead from the board's J3 connector, then press Enter (S to skip): ").strip()
            if text.lower() != "s":
                unplugged = _scan(i2c)
                read("Plug the lead back into J3, then press Enter: ")
                sleep(0.5)
                plugged = _scan(i2c)
        out("1. I2C bus scan")
        if plugged is None:
            out("   The bus cannot be scanned: I2C error")
            find("The I2C bus does not work", "Check that I2C is enabled on the host and that SDA and SCL are "
                 "not shorted to each other or to GND")
        else:
            out("   Board plugged in:   %s" % _hexlist(plugged))
            if unplugged is not None:
                out("   Board unplugged:    %s" % _hexlist(unplugged))
                out("   Board's addresses:  %s" % _hexlist(plugged - unplugged))
            for a in sorted(plugged):
                if a in KNOWN_DEVICES:
                    out("   0x%02X: %s" % (a, KNOWN_DEVICES[a]))
            if unplugged is not None and address in unplugged:
                find("Another device answers at 0x%02X, the board's address, with the board unplugged" % address,
                     "Bridge the board's ADDR jumper (JP1) and use address 0x%02X, or move the other device to "
                     "another address or I2C bus" % (address ^ 1))
            elif unplugged is not None and (address ^ 1) in unplugged and (address ^ 1) in (ADDRESS, ADDRESS_ALT):
                out("   Note: another device uses 0x%02X; do not bridge ADDR on this board" % (address ^ 1))
            if address not in plugged:
                if (address ^ 1) in plugged and (unplugged is None or (address ^ 1) not in unplugged):
                    find("The board answers at 0x%02X, not 0x%02X" % (address ^ 1, address),
                         "The ADDR jumper (JP1) does not match: use address 0x%02X, or change the jumper"
                         % (address ^ 1))
                else:
                    find("Nothing answers at 0x%02X" % address,
                         "Check that VLOGIC (J3 pin 2) is connected to the host's 3.3 V and SDA/SCL "
                         "(J3 pins 3 and 4) are wired; see Troubleshooting, fault E1")
        out("")

        # 2. the DAC
        out("2. Setpoint DAC at 0x%02X" % address)
        status = None
        try:
            status = DacStatus(i2c.readfrom(address, 5))
            out("   Code %d (EEPROM %d), power-down %d (EEPROM %d), ready %d, power-on reset %d"
                % (status.code, status.eeprom_code, status.pd, status.eeprom_pd, status.ready, status.por))
            out("   Raw %s" % " ".join("%02X" % b for b in status.raw))
            if status.powered_down:
                out("   The DAC is in a power-down mode (normal after a fault; the library resets it)")
        except OSError as e:
            out("   No answer (%s)" % e)
        out("")

        # 3. read-back
        out("3. %s test, %g s" % ("Read-only" if read_only else "Read-back", duration_s))
        if status is not None and read_only:
            write("Step 2 of 2: reading the DAC for %g seconds without changing anything." % duration_s)
            codes, errors = [], 0
            t0 = _now()
            while _now() - t0 < duration_s:
                try:
                    st = DacStatus(i2c.readfrom(address, 5))
                    codes.append((st.code, st.pd))
                except OSError:
                    errors += 1
                sleep(INTERVAL_S)
            glitches = sum(1 for i in range(1, len(codes) - 1)
                           if codes[i] != codes[i - 1] and codes[i - 1] == codes[i + 1])
            changes = sum(1 for i in range(1, len(codes)) if codes[i] != codes[i - 1]) - 2 * glitches
            out("   %d reads: %d glitches, %d setpoint changes, %d failed transfers"
                % (len(codes) + errors, glitches, max(0, changes), errors))
            if glitches or errors:
                find("%d reads were corrupted or failed while the output channel was running" % (glitches + errors),
                     "The I2C wires pick up noise from the output leads: keep them under 30 cm, twist each of SDA and SCL "
                     "with a GND wire, route them away from the output leads and the load, and connect J3 GND "
                     "directly to the host")
        elif status is not None:
            write("Step 2 of 2: read-back test, %g seconds. The output channel is not switched on." % duration_s)
            code = status.code
            pd = status.pd
            buf = bytes((((pd & 3) << 4) | (code >> 8), code & 0xFF))   # fast write, same code and mode
            checks = wrong = errors = 0
            wrong_values = {}
            t0 = _now()
            while _now() - t0 < duration_s:
                checks += 1
                try:
                    i2c.writeto(address, buf)
                    s = DacStatus(i2c.readfrom(address, 5))
                    if s.code != code or s.pd != pd:
                        wrong += 1
                        key = (s.code, s.pd)
                        wrong_values[key] = wrong_values.get(key, 0) + 1
                except OSError:
                    errors += 1
                sleep(INTERVAL_S)
            out("   %d checks: %d wrong read-backs, %d failed transfers" % (checks, wrong, errors))
            for (c, p), n in sorted(wrong_values.items(), key=lambda kv: -kv[1])[:5]:
                out("   Read back code %d, power-down %d: %d times (expected %d, %d)" % (c, p, n, code, pd))
            if wrong or errors:
                share = 100.0 * (wrong + errors) / checks
                if wrong and wrong_values and len(wrong_values) == 1 and wrong == checks:
                    find("Every read-back gives the same wrong value",
                         "The DAC is not holding writes: if there is no address conflict (step 1), the board "
                         "may be faulty; send this report to PinGoblin support")
                else:
                    find("%.1f %% of transfers failed or read back wrong" % share,
                         "Keep the I2C wires under 30 cm, twist each of SDA and SCL with a GND wire, route them "
                         "away from the output leads, check the J3 connector, and power VLOGIC from the "
                         "host's 3.3 V pin")
        else:
            out("   Skipped: the DAC does not answer")
        out("")

        # 4. host
        out("4. Host")
        if host_checks and not MICROPYTHON:
            th = _command(["vcgencmd", "get_throttled"])
            if th is None:
                out("   Under-voltage check: not available (not a Raspberry Pi)")
            else:
                out("   %s" % th)
                try:
                    flags = int(th.split("=")[1], 16)
                except (IndexError, ValueError):
                    flags = 0
                if flags & 0x50001:
                    find("The Raspberry Pi has seen under-voltage",
                         "Use the official Raspberry Pi supply, or the board's 5 V output if it has one; under-voltage can also "
                         "make VLOGIC dip")
            svc = _command(["systemctl", "is-active", "lm5176-supply"])
            if svc is not None:
                out("   lm5176-supply service: %s" % svc)
                if svc == "active" and not read_only:
                    find("The lm5176-supply service is running",
                         "Stop it while testing (sudo systemctl stop lm5176-supply) and run the diagnostic again")
        else:
            out("   Not checked")
        out("")

        # verdict
        out("Result")
        if rep.ok:
            out("   No problem found on the I2C connection.")
            if not read_only:
                out("   If fault E2 still appears, it may happen only under load: start your program with the")
                out("   load running, then run this again with --read-only (Python: read_only=True), and send")
                out("   both reports.")
        for i, (cause, action) in enumerate(rep.findings, 1):
            out("   %d. %s." % (i, cause))
            out("      %s." % action)
        out("")
        out("Send this report to PinGoblin support by email, with a photo of the wiring to J3.")
        write("")
    finally:
        if own:
            i2c.close()
    return rep


def _main():
    import argparse
    ap = argparse.ArgumentParser(description="Check the PinGoblin LM5176 board's I2C connection and print a report "
                                             "for PinGoblin support.")
    ap.add_argument("--address", type=lambda s: int(s, 0), default=ADDRESS, help="DAC address, 0x60 or 0x61")
    ap.add_argument("--bus", type=int, default=1, help="I2C bus number (default 1)")
    ap.add_argument("--seconds", type=int, default=DURATION_S, help="length of the read-back test (default 30)")
    ap.add_argument("--no-unplug", action="store_true", help="skip the unplug step")
    ap.add_argument("--read-only", action="store_true",
                    help="only read the DAC, for use while another program runs the output channel with the load")
    ap.add_argument("--save", metavar="FILE", default="pingoblin-report.txt",
                    help="also save the report to FILE (default pingoblin-report.txt)")
    args = ap.parse_args()
    try:
        rep = run(address=args.address, bus=args.bus, duration_s=args.seconds,
                  unplug=not (args.no_unplug or args.read_only), read_only=args.read_only)
    except (OSError, DACNotFoundError) as e:
        print("The I2C bus cannot be opened (%s): enable I2C with sudo raspi-config, Interface Options, I2C" % e)
        sys.exit(2)
    if args.save:
        with open(args.save, "w") as f:
            f.write(rep.text())
        print("Report saved to %s" % args.save)
    sys.exit(0 if rep.ok else 1)


if __name__ == "__main__":
    _main()
