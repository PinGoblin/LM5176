/*
 * PinGoblin LM5176: Calibrate
 *
 * Measures Channel B at three settings (7, 20 and 29 V) with your meter and prints a line to
 * paste into your own sketch, after board.begin(). Channel B is then accurate to about
 * +/-0.06 V with a meter accurate to +/-(0.1 % + 2 digits).
 *
 * 1. Wire the board as in the Basic example and connect the main supply.
 * 2. Disconnect the load from J2 and connect a meter, on DC volts, to J2.
 * 3. Upload this sketch, open the Serial Monitor at 115200 baud with "Newline" line endings,
 *    and type each meter reading when asked.
 *
 * For 2 points use {9, 28}; for 4 points use {6, 14, 24, 30}.
 */
#include <PinGoblin_LM5176.h>

const int EN_B_PIN = 7;
const float VLOGIC = 5.0;  // the voltage on VLOGIC: the same value as in your own sketch

const uint8_t POINTS = 3;
const float SETTINGS[POINTS] = {7.0, 20.0, 29.0};

LM5176PowerBoard board(EN_B_PIN, VLOGIC);

float askReading(float setting) {
  while (true) {
    Serial.print(F("Channel B set to "));
    Serial.print(setting, 0);
    Serial.println(F(" V. Type the meter reading (V) and press Enter:"));
    while (!Serial.available()) {
      board.poll();
      delay(100);
    }
    String text = Serial.readStringUntil('\n');
    text.trim();
    text.replace(',', '.');
    float v = text.toFloat();
    if (v > 1.0) return v;
    Serial.println(F("Type the reading as a number, for example 20.04"));
  }
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(100);
  while (!Serial) {
  }
  board.setErrorStream(&Serial);
  if (!board.begin()) {
    Serial.println(F("Board not found: check the wiring and reset"));
    return;
  }
  Serial.println(F("Channel B calibration. Disconnect the load from J2 and connect a meter (DC volts) to J2."));
  float readings[POINTS];
  for (uint8_t i = 0; i < POINTS; i++) {
    if (!board.enable(SETTINGS[i])) return;
    delay(2000);
    readings[i] = askReading(SETTINGS[i]);
  }
  board.disable();
  if (!board.setCalibration(SETTINGS, readings, POINTS)) {
    Serial.println(F("Readings rejected: reset the Arduino to try again"));
    return;
  }
  Serial.println(F("Done. Channel B is off. Paste these lines into your sketch, after board.begin():"));
  Serial.println();
  Serial.print(F("  const float CAL_SETTINGS[] = {"));
  for (uint8_t i = 0; i < POINTS; i++) {
    Serial.print(SETTINGS[i], 1);
    Serial.print(i + 1 < POINTS ? F(", ") : F("};\n"));
  }
  Serial.print(F("  const float CAL_READINGS[] = {"));
  for (uint8_t i = 0; i < POINTS; i++) {
    Serial.print(readings[i], 3);
    Serial.print(i + 1 < POINTS ? F(", ") : F("};\n"));
  }
  Serial.print(F("  board.setCalibration(CAL_SETTINGS, CAL_READINGS, "));
  Serial.print(POINTS);
  Serial.println(F(");"));
}

void loop() {
  board.poll();
  delay(1000);
}
