/*
 * PinGoblin LM5176: Basic
 *
 * Switches the output channel on at 12 V and checks the board every second. Run it with the supply switched
 * in and nothing connected to J2, or with a load rated for 12 V.
 *
 * Wiring (Arduino Uno, Nano or Mega; 5 V logic):
 *   J3 pin 1 GND    -> GND
 *   J3 pin 2 VLOGIC -> 5V
 *   J3 pin 3 SDA    -> SDA (A4 on Uno and Nano, 20 on Mega)
 *   J3 pin 4 SCL    -> SCL (A5 on Uno and Nano, 21 on Mega)
 *   J3 pin 5 enable -> pin 7
 * On a 3.3 V board, connect VLOGIC to 3.3V and change VLOGIC below to 3.3.
 */
#include <PinGoblin_LM5176.h>

const int EN_PIN = 7;
const float VLOGIC = 5.0;  // the voltage on VLOGIC: measure the 5V pin and enter it for best accuracy

LM5176PowerBoard board(EN_PIN, VLOGIC);

void setup() {
  Serial.begin(115200);
  board.setErrorStream(&Serial);  // faults are printed once, with what to do

  if (!board.begin()) {
    Serial.println(F("Board not ready yet; it is retried in loop()"));
  }
  if (board.enable(12.0)) {
    Serial.print(F("Output channel on at "));
    Serial.print(board.setpoint(), 2);
    Serial.println(F(" V"));
  }
}

void loop() {
  static unsigned long last = 0;
  if (millis() - last >= 1000) {   // poll about once a second
    last = millis();
    LM5176Fault f = board.poll();  // restores the output channel by itself once a fault has cleared
    Serial.print(F("Output channel "));
    Serial.print(board.outputOn() ? F("on, ") : F("off, "));
    Serial.print(board.setpoint(), 2);
    Serial.print(F(" V, fault "));
    Serial.println(f == LM5176_OK ? "none" : board.faultCode());
  }
}
