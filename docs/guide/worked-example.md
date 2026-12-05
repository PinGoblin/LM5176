# Worked example: two 24 V fans on a Raspberry Pi

This example runs two 24 V fans, **rear-left** and **rear-right**, from a Raspberry Pi. The
fans are driven by a PinGoblin DRV8874 motor board, powered at 24 V by the PinGoblin LM5176. A
PinGoblin ADS1115 board measures each fan's current, so that a jammed fan is detected and stopped.

## Parts

| Item | Notes |
|---|---|
| PinGoblin LM5176 power board | |
| PinGoblin DRV8874 motor board | Drives both fans |
| PinGoblin ADS1115 board | Measures the fan currents. Address 0x48 (default) |
| Raspberry Pi | Any model with the 40-pin header, Raspberry Pi OS |
| 24 V 10 A adapter | 5.5 × 2.1 mm plug, centre positive |
| Two 24 V DC fans or motors | Up to 2 A each |
| XT30 lead, male to female | 16 AWG, as short as practical. Joins the LM5176 to the motor board |
| Jumper wires | Female-to-female, for the headers. 22 AWG or thicker for the 5 V and GND wires |
| Two 100 nF ceramic capacitors | One across each fan's terminals, to reduce electrical noise |

## Connections

Make every connection with the adapter unplugged.

### Power

1. Connect the **LM5176 J2** (XT30 socket) to the **motor board J1** (XT30) with the XT30 lead.
2. Connect the **rear-left** fan to the motor board's **J4 (motor A)**, and the **rear-right** fan to
   **J5 (motor B)**. Solder a 100 nF capacitor across each fan's own terminals, and twist each pair
   of fan wires together.

### Raspberry Pi to the boards

The Pi's 3.3 V, GND and I²C pins are shared by several boards. Use the spare 3V3 and GND pins on the
Pi header, or join the wires with a small splice or breadboard.

| Raspberry Pi pin | Signal | LM5176 | Motor board J3 | ADS1115 J1 |
|---|---|---|---|---|
| 2 (5V) | 5 V to the Pi | J4 pin 2 (5V) | — | — |
| 6 (GND) | 5 V return | J4 pin 1 (GND) | — | — |
| 9, 14 or 20 (GND) | Ground | J3 pin 1 (GND) | 1 (GND) | 2 (GND) |
| 1 or 17 (3V3) | 3.3 V logic supply | J3 pin 2 (VLOGIC) | 2 (VLOGIC) | 1 (VDD) |
| 3 (GPIO2, SDA) | I²C data | J3 pin 3 (SDA) | — | 4 (SDA) |
| 5 (GPIO3, SCL) | I²C clock | J3 pin 4 (SCL) | — | 3 (SCL) |
| 11 (GPIO17) | Channel B on/off | J3 pin 5 (EN_B) | — | — |
| 32 (GPIO12) | Rear-left speed | — | 3 (A_EN) | — |
| 29 (GPIO5) | Rear-left direction | — | 4 (A_PH) | — |
| 33 (GPIO13) | Rear-right speed | — | 5 (B_EN) | — |
| 31 (GPIO6) | Rear-right direction | — | 6 (B_PH) | — |
| 37 (GPIO26) | Motor board sleep | — | 9 (nSLEEP) | — |
| 35 (GPIO19) | Motor board fault | — | 10 (nFAULT) | — |

### Motor board to the ADS1115

| Motor board J3 | ADS1115 | Measures |
|---|---|---|
| 7 (A_ISENSE) | J2 pin 3 (CH0 SIG) | Rear-left current |
| 8 (B_ISENSE) | J3 pin 3 (CH1 SIG) | Rear-right current |

Only the SIG pins are used on the ADS1115 sensor headers: leave their GND and VDD pins unconnected.

!!! warning "3.3 V only"
    Connect every VLOGIC and VDD pin to the Pi's **3V3** pins, never to 5V. The Pi is powered from the
    LM5176's J4: do not connect J4 to any VLOGIC or VDD pin.

## Software

1. Plug in the 24 V adapter. The LM5176's 5V LED lights and the Pi starts.
2. Enable I²C: run `sudo raspi-config`, choose **Interface Options → I2C**, and reboot.
3. Check the I²C wiring: `i2cdetect -y 1` shows **48** (ADS1115) and **60** (LM5176).
4. Install the three libraries in a virtual environment (gpiozero comes from Raspberry Pi OS):

    ```sh
    python3 -m venv --system-site-packages ~/fans
    ~/fans/bin/pip install git+https://github.com/PinGoblin/LM5176 \
        "git+https://github.com/PinGoblin/DRV8874#subdirectory=python" \
        "git+https://github.com/PinGoblin/ADS1115#subdirectory=python"
    ```

5. Save the program below as `~/fans.py`. Set `SUPPLY_VOLTS` to your fans' rated voltage and
   `FAN_AMPS` to the current on the fan's label.

```python
"""Run the rear-left and rear-right fans at a set speed until Ctrl+C."""
import time

from pingoblin_ads1115 import ADS1115
from pingoblin_lm5176 import LM5176Error, PowerBoard
from pingoblin_motor import MotorBoard, MotorError

SUPPLY_VOLTS = 24.0    # Channel B voltage: the fans' rated voltage
FAN_AMPS = 1.5         # each fan's rated current, from its label
SPEED_PC = 80          # fan speed, 0-100 %

# 1. Supply the motor board: Channel B on at 24 V.
power = PowerBoard(en_pin=17)
power.enable(SUPPLY_VOLTS)
time.sleep(0.5)        # let the motor board's supply settle

# 2. The motor board, with current sensing through the ADS1115.
adc = ADS1115(bus=1, address=0x48, rate=860)
fans = MotorBoard("rear", a_en=12, a_ph=5, b_en=13, b_ph=6, sleep_pin=26, fault_pin=19,
                  adc=adc, a_sense_channel=0, b_sense_channel=1,
                  motor_names=("rear-left", "rear-right"),
                  motor_options=dict(ramp_time=2.0, continuous_current=FAN_AMPS))
fans.start_monitor(on_fault=lambda fault: print("Fan fault:", fault, flush=True))

# 3. Keep both fans running, and report their currents every 5 s.
try:
    while True:
        try:
            power.poll()                       # checks the LM5176 and recovers from faults
        except LM5176Error as e:
            print("Power board:", e, flush=True)
        for fan in fans:
            try:
                if not fan.is_running:
                    fan.forward(SPEED_PC)      # start, or restart after a fault has cleared
            except MotorError as e:
                print(f"{fan.name}: {e}", flush=True)
        currents = ", ".join(f"{fan.name} {fan.current or 0:.2f} A" for fan in fans)
        print(currents, flush=True)
        time.sleep(5)
except KeyboardInterrupt:
    pass
finally:
    fans.close()        # stops both fans
    power.close()       # Channel B off; restored at 24 V when the program starts again
    adc.close()
```

6. Run it:

    ```sh
    ~/fans/bin/python ~/fans.py
    ```

    Both fans ramp up to 80 % over about 2 seconds, and the program prints their currents every
    5 seconds. Press **Ctrl+C** to stop.

## Fault behaviour

| Event | What happens |
|---|---|
| A fan jams | The motor board library detects the stall from the ADS1115 reading and brakes that fan. The program tries to restart it every 5 s and reports the fault |
| A fan draws more than `FAN_AMPS` for 5 s | Reported as an overload, and the fan is stopped and restarted as above |
| The LM5176's 3.3 V or I²C wires come loose | Channel B switches off, which stops both fans. When the wires are reconnected, Channel B and the fans restart |
| The program stops | Both fans stop and Channel B switches off |

## Starting at boot

To run the program as a service, follow [Running as a service](../api/guide/service.md), with this
`ExecStart` line (replace `pi` with your user name):

```ini
ExecStart=/home/pi/fans/bin/python /home/pi/fans.py
```
