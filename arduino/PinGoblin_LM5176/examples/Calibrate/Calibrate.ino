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
 *    and type each meter reading when asked. Each reading is asked for twice, to catch typing
 *    mistakes.
 *
 * For 2 points use {9, 28}; for 4 points use {6, 14, 24, 30}.
 */
#include <PinGoblin_LM5176.h>

const int EN_B_PIN = 7;
const float VLOGIC = 5.0;  // the voltage on VLOGIC: the same value as in your own sketch

const uint8_t POINTS = 3;
const float SETTINGS[POINTS] = {7.0, 20.0, 29.0};

LM5176PowerBoard board(EN_B_PIN, VLOGIC);

float typeNumber(float setting, bool again) {
  while (true) {
    if (again) {
      Serial.print(F("Check the meter and type the "));
      Serial.print(setting, 0);
      Serial.println(F(" V reading again:"));
    } else {
      Serial.print(F("Channel B set to "));
      Serial.print(setting, 0);
      Serial.println(F(" V. Type the meter reading (V) and press Enter:"));
    }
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

// Each reading is typed twice; it is used once two entries in a row agree.
float askReading(float setting) {
  float first = typeNumber(setting, false);
  while (true) {
    float again = typeNumber(setting, true);
    if (fabs(again - first) <= 0.03 + 0.001 * fabs(again)) return again;
    Serial.println(F("The two readings differ."));
    first = again;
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
  // Readings that do not fit are set and read again. A reading that comes back the same is
  // confirmed; one that comes back different replaces the first.
  uint8_t confirmed = 0, impossible = 0;
  for (uint8_t pass = 0; pass < 3; pass++) {
    uint8_t flags = board.screenCalibration(SETTINGS, readings, POINTS, confirmed, &impossible);
    if (flags == 0 || (flags & ~(confirmed & impossible)) == 0) break;
    for (uint8_t i = 0; i < POINTS; i++) {
      if (!(flags & (1 << i))) continue;
      Serial.print(F("Check: the "));
      Serial.print(SETTINGS[i], 0);
      Serial.print(F(" V reading, "));
      Serial.print(readings[i], 3);
      Serial.println(F(" V, does not fit. Reading it again."));
      if (!board.enable(SETTINGS[i])) return;
      delay(2000);
      float again = askReading(SETTINGS[i]);
      if (fabs(again - readings[i]) <= 0.03 + 0.001 * fabs(again)) {
        confirmed |= (uint8_t)(1 << i);
      } else {
        readings[i] = again;
        confirmed &= (uint8_t)~(1 << i);
      }
    }
  }
  board.disable();
  if (!board.setCalibration(SETTINGS, readings, POINTS, confirmed)) {
    Serial.println(F("Readings rejected: check that no load is connected and the meter is on DC volts at J2,"));
    Serial.println(F("then reset the Arduino to try again"));
    return;
  }
  if (board.calibrationFlags()) {
    for (uint8_t i = 0; i < POINTS; i++) {
      if (board.calibrationFlags() & (1 << i)) {
        Serial.print(F("The "));
        Serial.print(SETTINGS[i], 0);
        Serial.println(F(" V reading is not possible on this board and was not used."));
        readings[i] = NAN;
      }
    }
  }
  Serial.println(F("Done. Channel B is off. Paste these lines into your sketch, after board.begin():"));
  Serial.println();
  uint8_t used = 0;
  for (uint8_t i = 0; i < POINTS; i++)
    if (!isnan(readings[i])) used++;
  Serial.print(F("  const float CAL_SETTINGS[] = {"));
  for (uint8_t i = 0, k = 0; i < POINTS; i++) {
    if (isnan(readings[i])) continue;
    Serial.print(SETTINGS[i], 1);
    Serial.print(++k < used ? F(", ") : F("};\n"));
  }
  Serial.print(F("  const float CAL_READINGS[] = {"));
  for (uint8_t i = 0, k = 0; i < POINTS; i++) {
    if (isnan(readings[i])) continue;
    Serial.print(readings[i], 3);
    Serial.print(++k < used ? F(", ") : F("};\n"));
  }
  Serial.print(F("  board.setCalibration(CAL_SETTINGS, CAL_READINGS, "));
  Serial.print(used);
  Serial.println(F(", 0xFF);   // 0xFF: these readings were checked when they were taken"));
}

void loop() {
  board.poll();
  delay(1000);
}
