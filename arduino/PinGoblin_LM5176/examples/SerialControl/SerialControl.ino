/*
 * PinGoblin LM5176: SerialControl
 *
 * Control the output channel from the Serial Monitor (115200 baud, "Newline" line ending):
 *   a number, for example 24.5   set the output channel to that voltage (6 to 30 V)
 *   on                           switch the output channel on
 *   off                          switch the output channel off
 *   save                         store the setpoint now for the next power-up
 *   status                       show the board's state
 *
 * Wiring: as in the Basic example (enable pin on pin 7, VLOGIC to 5V).
 */
#include <PinGoblin_LM5176.h>

const int EN_PIN = 7;
const float VLOGIC = 5.0;

LM5176PowerBoard board(EN_PIN, VLOGIC);

void printStatus() {
  Serial.print(F("Output channel "));
  Serial.print(board.outputOn() ? F("on") : F("off"));
  Serial.print(F(", setpoint "));
  Serial.print(board.setpoint(), 2);
  Serial.print(F(" V, stored for power-up "));
  Serial.print(board.savedSetpoint(), 2);
  Serial.print(F(" V, fault "));
  Serial.println(board.fault() == LM5176_OK ? "none" : board.faultCode());
}

void setup() {
  Serial.begin(115200);
  board.setErrorStream(&Serial);
  board.begin();
  Serial.println(F("Type a voltage (6-30), on, off, save or status"));
  printStatus();
}

void loop() {
  static unsigned long last = 0;
  if (millis() - last >= 1000) {   // poll about once a second
    last = millis();
    board.poll();
  }

  if (!Serial.available()) return;
  String cmd = Serial.readStringUntil('\n');
  cmd.trim();
  if (cmd.length() == 0) return;

  bool ok = true;
  if (cmd == "on") {
    ok = board.enable();
  } else if (cmd == "off") {
    board.disable();
  } else if (cmd == "save") {
    board.save();
    ok = board.lastError() == LM5176_OK;
  } else if (cmd == "status") {
  } else if (isDigit(cmd.charAt(0))) {
    ok = board.setVoltage(cmd.toFloat());
  } else {
    Serial.println(F("Type a voltage (6-30), on, off, save or status"));
    return;
  }
  if (!ok) Serial.println(board.lastErrorMessage());
  printStatus();
}
