# Calibrating Channel B (optional)

Without calibration, Channel B is within about ±0.8 V of the setting (see
[Channel B accuracy](accuracy.md)). Calibration measures Channel B with your meter at a few
settings and stores a correction, so that every later setting is within about ±0.06 V. It takes
about two minutes and is needed only once per board.

## What you need

- A digital multimeter on its DC volts range. The result can be no more accurate than the meter:
  use one accurate to ±(0.1 % + 2 digits) or better, reading to 0.01 V.
- The board wired and working as in [Quick start](quick-start.md).

## Choosing a calibration

| Calibration | Settings (V) | Time | Channel B within (V) |
|---|---|---|---|
| 2-point | 9, 28 | about 1.5 min | ±0.08 |
| 3-point (recommended) | 7, 20, 29 | about 2 min | ±0.06 |
| 4-point | 6, 14, 24, 30 | about 2.5 min | ±0.05 |

The figures are for almost every board, with a ±(0.1 % + 2 digits) meter, from 6 V to 30 V with no
load. The settings shown give the best accuracy for each number of points.

## Calibrating

1. Stop any program that is using the board. On a Raspberry Pi running the supply as a service,
    stop the service first: `sudo systemctl stop lm5176-supply`.
2. Disconnect the load from J2.
3. Set the meter to DC volts and hold or clip its probes on J2: red on "+", black on "−".
4. Run the calibration. It switches Channel B on at each setting in turn and asks for the meter
    reading. Wait until the reading is steady, then type it as shown on the meter, for example
    `20.04`, and press Enter. Each reading is asked for twice: look at the meter again and type it
    again. This catches typing mistakes.

    === "Raspberry Pi"

        ```
        python3 -m pingoblin_lm5176.calibration
        ```

        If your program runs as a service (see [Running as a service](../api/guide/service.md)),
        start the command with `sudo`, so that the service uses the calibration:
        `sudo python3 -m pingoblin_lm5176.calibration`.

        Add `--points 2` or `--points 4` for the other calibrations, `--en-pin` if EN_B is not on
        GPIO17, and `--address 0x61` for a board with its ADDR jumper bridged.

    === "MicroPython (Pico)"

        In the REPL (for example in Thonny):

        ```python
        from machine import I2C, Pin
        from pingoblin_lm5176 import PowerBoard
        from pingoblin_lm5176.calibration import run

        board = PowerBoard(I2C(0, sda=Pin(4), scl=Pin(5), freq=400000), en_pin=6)
        run(board)                      # run(board, 2) or run(board, 4) for the other calibrations
        ```

    === "Arduino"

        Open **File › Examples › PinGoblin LM5176 › Calibrate**, set `EN_B_PIN` and `VLOGIC` to the
        values in your own sketch, and upload it. Open the Serial Monitor at 115200 baud with
        **Newline** line endings and type each reading when asked. At the end the sketch prints
        three lines: paste them into your own sketch's `setup()`, after `board.begin()`.

5. If a reading does not fit, the calibration says so, sets that voltage again and asks for the
    reading again. Check the meter and type what it shows. A reading that comes back the same is
    used; a reading no board can produce is never used.
6. When the calibration finishes, Channel B returns to its previous setting and on/off state.
    Reconnect the load, and restart the service if you stopped it.

On a Raspberry Pi or Pico, the calibration is stored with the board's other settings and is used
automatically every time a program starts. A second board, with its ADDR jumper bridged, has its
own calibration.

## Checking the result

Set Channel B to a voltage your load uses, with the meter still on J2 and no load. The meter shows
the setting within the figure in the table above.

## How readings are checked

Every reading is checked before it is used, against limits worked out from the worst-case values
of the board's parts:

- **Possible:** the reading is within the range any board can produce at that setting.
- **Consistent:** the readings rise with the setting at a rate a board can have, and each lies
  close to a straight line through the others (3 and 4 readings).
- **Same as before:** when the board is calibrated again, each reading agrees with the calibration
  it replaces, allowing for a different meter.

A reading that fails is not used until its voltage has been set and read again. Typing each
reading twice catches typing mistakes of any size; the checks above catch a slipped probe or a
misread meter, and the more readings, the smaller the mistake they catch.

## Repeating or removing the calibration

Run the calibration again at any time: the new readings replace the old ones. If the readings are
rejected, the calibration in use is kept and the calibration can be repeated straight away.

To remove the calibration:

=== "Raspberry Pi"

    ```
    python3 -m pingoblin_lm5176.calibration --clear
    ```

=== "MicroPython (Pico)"

    ```python
    board.clear_calibration()
    ```

=== "Arduino"

    Remove the `setCalibration()` line from your sketch.

## The highest setting after calibration

Some boards reach slightly less than 30 V. On a calibrated board set above its highest voltage,
Channel B runs at its highest voltage and the display alternates **A2** with the setting. Set a
lower voltage, for example 29.5 V, to clear it. See [Fault codes](leds.md#fault-codes).
