# Running as a service

To keep the output channel on whenever the Pi is running, run a small program as a systemd
service. The program restores the output channel at start-up and polls the board; systemd restarts it if it
stops.

1. Save this as `/usr/local/bin/lm5176-supply.py` (set the voltage your load needs):

    ```python
    import time
    from pingoblin_lm5176 import PowerBoard, LM5176Error

    board = PowerBoard(en_pin=17)
    board.enable(24.0)
    while True:
        try:
            board.poll()
        except LM5176Error as e:
            print("Fault:", e, flush=True)
            # e.g. Fault: E1: MCP4725 setpoint DAC (0x60) did not answer ...
        time.sleep(1)
    ```

2. Save this as `/etc/systemd/system/lm5176-supply.service`:

    ```ini
    [Unit]
    Description=PinGoblin LM5176 adjustable supply
    After=multi-user.target

    [Service]
    ExecStart=/usr/bin/python3 /usr/local/bin/lm5176-supply.py
    Restart=always
    RestartSec=2

    [Install]
    WantedBy=multi-user.target
    ```

3. Start it, and start it at every boot:

    ```sh
    sudo systemctl daemon-reload
    sudo systemctl enable --now lm5176-supply
    journalctl -u lm5176-supply -f       # view the log
    ```

The service runs as root, so it uses root's state file. To calibrate a board that is run by the
service, use `sudo python3 -m pingoblin_lm5176.calibration` (see
Calibrating the output channel ([1 Channel](../../guide-1ch/calibration.md), [2 Channel](../../guide/calibration.md))).

`examples/supply_service.py` in the repository is the same program with command-line options.
