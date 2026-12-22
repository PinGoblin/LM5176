# Worked example: two 24 V motors on a Raspberry Pi

This example runs two 24 V DC motors, **rear-left** and **rear-right**, from a Raspberry Pi. The
motors are driven by a PinGoblin DRV8874 motor board, powered at 24 V by the PinGoblin 2 Channel
DC to DC Converter. A PinGoblin ADS1115 board measures each motor's current, so that a stalled motor is detected and
stopped.

## Parts

| Item | Notes |
|---|---|
| PinGoblin 2 Channel DC to DC Converter | |
| PinGoblin DRV8874 motor board | Drives both motors |
| PinGoblin ADS1115 board | Measures the motor currents. Address 0x48 (default) |
| Raspberry Pi | Any model with the 40-pin header, Raspberry Pi OS |
| 24 V 10 A adapter | 5.5 × 2.1 mm plug, centre positive |
| Two 24 V DC motors | Up to 2 A each |
| Two wires, red and black | 18 AWG (0.75 mm²) or thicker, as short as practical. Join the converter to the motor board |
| Jumper wires | Female-to-female, for the headers. 22 AWG or thicker for the 5 V and GND wires |
| Two 100 nF ceramic capacitors | One across each motor's terminals, to reduce electrical noise |

## Connections

Make every connection with the adapter unplugged.

### Power

1. Connect the **converter J2** to the **motor board J2 (VIN)** with the two wires: red from "+" to VIN+, black from "−" to GND.
2. Connect the **rear-left** motor to the motor board's **J4 (motor A)**, and the **rear-right** motor
   to **J5 (motor B)**. Solder a 100 nF capacitor across each motor's own terminals, and twist each
   pair of motor wires together.

### Raspberry Pi to the boards

The Pi's 3.3 V, GND and I²C pins are shared by several boards. Use the spare 3V3 and GND pins on the
Pi header, or join the wires with a small splice or breadboard.

| Raspberry Pi pin | Signal | Converter | Motor board J3 | ADS1115 J1 |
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
    Connect every VLOGIC and VDD pin to the Pi's **3V3** pins, never to 5V or to J4. See
    [Important safety information](safety.md).

## Software

1. Plug in the 24 V adapter. The converter's Channel A LED (D2) lights and the Pi starts.
2. Enable I²C and check the wiring as in [Installing the software](installation.md):
   `i2cdetect -y 1` shows **48** (ADS1115) and **60** (converter).
3. Install the three libraries in a virtual environment (gpiozero comes from Raspberry Pi OS):

    ```sh
    python3 -m venv --system-site-packages ~/motors
    ~/motors/bin/pip install git+https://github.com/PinGoblin/LM5176 \
        "git+https://github.com/PinGoblin/DRV8874#subdirectory=python" \
        "git+https://github.com/PinGoblin/ADS1115#subdirectory=python"
    ```

4. Save the program below as `~/motors.py`. Set `SUPPLY_VOLTS` to your motors' rated voltage and
   `MOTOR_AMPS` to the rated current on the motor's label.

```python
"""Run the rear-left and rear-right motors at a set speed until Ctrl+C."""
import time

from pingoblin_ads1115 import ADS1115
from pingoblin_lm5176 import LM5176Error, PowerBoard
from pingoblin_motor import MotorBoard, MotorError

SUPPLY_VOLTS = 24.0    # Channel B voltage: the motors' rated voltage
MOTOR_AMPS = 1.5       # each motor's rated current, from its label
SPEED_PC = 80          # motor speed, 0-100 %

# 1. Supply the motor board: Channel B on at 24 V.
power = PowerBoard(en_pin=17)
power.enable(SUPPLY_VOLTS)
time.sleep(0.5)        # let the motor board's supply settle

# 2. The motor board, with current sensing through the ADS1115.
adc = ADS1115(bus=1, address=0x48, rate=860)
motors = MotorBoard("rear", a_en=12, a_ph=5, b_en=13, b_ph=6, sleep_pin=26, fault_pin=19,
                    adc=adc, a_sense_channel=0, b_sense_channel=1,
                    motor_names=("rear-left", "rear-right"),
                    motor_options=dict(ramp_time=2.0, continuous_current=MOTOR_AMPS))
motors.start_monitor(on_fault=lambda fault: print("Motor fault:", fault, flush=True))
# e.g. Motor fault: [stall] rear.rear-left: motor stalled (3.10 A for 0.5 s): check for a jam or too much load

# 3. Keep both motors running, and report their currents every second.
try:
    while True:
        try:
            power.poll()                       # checks the converter and recovers from faults
        except LM5176Error as e:
            print("Converter:", e, flush=True)
            # e.g. Converter: E1: MCP4725 setpoint DAC (0x60) did not answer ...
        for motor in motors:
            try:
                if not motor.is_running:
                    motor.forward(SPEED_PC)    # start, or restart after a fault has cleared
            except MotorError as e:
                print(f"{motor.name}: {e}", flush=True)
                # e.g. rear-left: [stall] rear.rear-left: motor stalled (3.10 A for 0.5 s): ...
        currents = ", ".join(f"{m.name} {m.current or 0:.2f} A" for m in motors)
        print(currents, flush=True)      # e.g. rear-left 1.12 A, rear-right 1.08 A
        time.sleep(1)
except KeyboardInterrupt:
    pass
finally:
    motors.close()      # stops both motors
    power.close()       # Channel B off; restored at 24 V when the program starts again
    adc.close()
```

5. Run it:

    ```sh
    ~/motors/bin/python ~/motors.py
    ```

    Both motors ramp up to 80 % over about 2 seconds, and the program prints their currents every
    second. Press **Ctrl+C** to stop.

## Fault behaviour

- **A motor stalls or is overloaded:** the motor board library stops that motor and reports the
  fault. The program restarts it once the fault has cleared. See
  [Faults](https://pingoblin.github.io/DRV8874/api/guide/faults/) in the motor board manual.
- **The converter reports a fault:** see [Fault codes](leds.md#fault-codes). An E fault switches
  Channel B off, which stops both motors; they restart when Channel B comes back.
- **The program stops:** both motors stop and Channel B switches off.

## Starting at boot

To run the program as a service, follow [Running as a service](../api/guide/service.md), with this
`ExecStart` line (replace `pi` with your user name):

```ini
ExecStart=/home/pi/motors/bin/python /home/pi/motors.py
```
