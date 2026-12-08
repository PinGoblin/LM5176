# Calibrating Channel B (optional)

Without calibration, Channel B is within about ±0.8 V of the setting (see
[Channel B accuracy](accuracy.md)). Calibration measures Channel B with your meter and stores a
correction. It starts with two readings, at 8 V and 29 V, which take about a minute; you can then
add more readings, one at a time, to improve the accuracy. It is needed only once per board.

## What you need

- A digital multimeter on its DC volts range. The result can be no more accurate than the meter:
  use one accurate to ±(0.1 % + 2 digits) or better, reading to 0.01 V.
- The board set up as in [Quick start](quick-start.md), steps 1 to 4: the host connected to J3 and
  the software installed. The host sets each calibration voltage, so it stays connected to J3
  throughout.
- The adapter plugged in. Calibrate at the input voltage you normally use.
- **Nothing connected to J2** except the meter.

!!! warning "Calibration switches J2 on at up to 29 V"
    Disconnect your load from J2 before calibrating. A load connected during calibration receives
    every calibration voltage, up to 29 V.

## Powering the host during calibration

You type the meter readings on a computer, so the host needs its usual connection to it:

| Host | During calibration |
|---|---|
| Raspberry Pi | No change: powered from J4 or from its own supply, as usual |
| Raspberry Pi Pico, Arduino Nano | USB to the computer for Thonny or the Serial Monitor. J4 can stay connected |
| Arduino Uno or Mega | **Disconnect J4 first**, then connect USB to the computer: these boards must not be powered from J4 and USB at the same time |
| Other hosts | As for programming: if the host has no diode on its USB input, disconnect J4 before connecting USB |

On a 5 V Arduino, the Channel B voltage scales with VLOGIC, which changes with the way the
Arduino is powered. Measure VLOGIC (J3 pin 2 to J3 pin 1) while calibrating and enter it as
`VLOGIC` in the Calibrate sketch. In your own sketch, enter VLOGIC measured the way the Arduino
normally runs, for example from J4. The calibration then holds for both. See
[Arduino notes](../api/guide/arduino.md#setpoint-accuracy-with-5-v-logic).

## How many readings

| Readings | Settings (V), in order | Time | Channel B within (V) |
|---|---|---|---|
| 2 | 8, 29 | about 1 min | ±0.09 |
| 3 (recommended) | 8, 29, then 20 | about 1.5 min | ±0.06 |
| 4 | 8, 29, 20, then 13 | about 2 min | ±0.06 |

The figures are for almost every board, with a ±(0.1 % + 2 digits) meter, from 6 V to 30 V with no
load. A fourth reading adds little accuracy, but lets a reading that does not fit be identified
and left out. You can also add a reading at a voltage of your own, such as the one your load uses,
up to six readings in all.

## Calibrating

1. Stop any program that is using the board. On a Raspberry Pi running the supply as a service,
    stop the service first: `sudo systemctl stop lm5176-supply`.
2. Unplug the adapter, disconnect the load from J2, and set up the host's power as in the table
    above. Then plug the adapter back in.
3. Set the meter to DC volts and connect it to J2: red on "+", black on "−". The probes can touch
    the contacts inside the J2 socket, or the free ends of a spare XT30 lead plugged into J2.
4. Run the calibration. It switches Channel B on at 8 V and asks for the meter reading. Wait until
    the reading is steady, then type it as shown on the meter, for example `8.04`, and press Enter.
    It does the same at 29 V, then saves the calibration.

    === "Raspberry Pi"

        ```
        python3 -m pingoblin_lm5176.calibration
        ```

        If your program runs as a service (see [Running as a service](../api/guide/service.md)),
        start the command with `sudo`, so that the service uses the calibration:
        `sudo python3 -m pingoblin_lm5176.calibration`.

        Add `--en-pin` if EN_B is not on GPIO17, and `--address 0x61` for a board with its ADDR
        jumper bridged.

    === "MicroPython (Pico)"

        In the REPL (for example in Thonny):

        ```python
        from machine import I2C, Pin
        from pingoblin_lm5176 import PowerBoard
        from pingoblin_lm5176.calibration import run

        board = PowerBoard(I2C(0, sda=Pin(4), scl=Pin(5), freq=400000), en_pin=6)
        run(board)
        ```

    === "Arduino"

        Open **File › Examples › PinGoblin LM5176 › Calibrate**, set `EN_B_PIN` and `VLOGIC` to the
        values in your own sketch, and upload it. Open the Serial Monitor at 115200 baud with
        **Newline** line endings and type each reading when asked. At the end the sketch prints
        three lines: paste them into your own sketch's `setup()`, after `board.begin()`.

5. The calibration then asks whether to add a reading. Press Enter to add one at the suggested
    voltage (20 V, then 13 V), type another voltage from 6 V to 30 V, or type `D` when done. The
    calibration is saved after every reading, so you can stop at any point.
6. If a reading does not fit, the calibration says so, sets that voltage again and asks for the
    reading again. Check the meter and type what it shows. A reading that comes back the same is
    used.
7. When the calibration finishes, Channel B returns to its previous setting and on/off state.
8. Unplug the adapter, remove the meter, reconnect the load to J2 and, if you disconnected it,
    J4. Plug the adapter back in, and restart the service if you stopped it.

On a Raspberry Pi or Pico, the calibration is stored with the board's other settings and is used
automatically every time a program starts. A second board, with its ADDR jumper bridged, has its
own calibration.

## Adding readings later

Prepare the board as for calibrating (steps 1 to 3 above), then add readings to the saved
calibration without taking the first ones again:

=== "Raspberry Pi"

    ```
    python3 -m pingoblin_lm5176.calibration --add
    ```

=== "MicroPython (Pico)"

    ```python
    run(board, add=True)
    ```

=== "Arduino"

    Run the Calibrate example again: it starts from the beginning.

## Checking the result

Before reconnecting the load, run your program (or the Quick start program) at the voltage your
load uses, with the meter still on J2. The meter shows the setting within the figure in the table
above.

## How readings are checked

A reading is asked for again only if:

- **it is outside 120 % of the expected range** at its setting. The expected range is the one in
  the [Channel B accuracy](accuracy.md) table, which holds almost every board; or
- **it is a clear outlier**, with 3 or more readings. Each reading is left out in turn and a
  straight line is drawn through the others. A reading is a clear outlier when it is further from
  that line than any board could be, and the readings left without it fit together: their slope
  is one a board can have and they lie on a straight line as closely as a real board's do.

With 4 or more readings the outlier is identified; with 3, each reading that could be the outlier
is asked for again. A wrong reading of 0.5 V or more is caught almost every time with 3 or more
readings; a good reading is asked for again very rarely (about 1 calibration in 1,000).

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

A very few boards (fewer than 2 in 1,000) reach slightly less than 30 V. On a calibrated board set
above its highest voltage,
Channel B runs at its highest voltage and the display alternates **A2** with the setting. Set a
lower voltage, for example 29.5 V, to clear it. See [Fault codes](leds.md#fault-codes).
