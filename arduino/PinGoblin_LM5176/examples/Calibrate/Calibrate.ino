/*
 * PinGoblin LM5176: Calibrate
 *
 * Measures the output channel with your meter at 8 V and 29 V, then offers to add readings (20 V, then
 * 13 V, or any voltage you choose) to improve the accuracy. At the end it prints lines to paste
 * into your own sketch, after board.begin(). With a meter accurate to +/-(0.1 % + 2 digits),
 * The output channel is then within about +/-0.09 V with 2 readings and +/-0.06 V with 3 or more.
 *
 * 1. Wire the board as in the Basic example. Switch the board's supply off, disconnect the load
 *    from J2 (calibration switches J2 on at up to 29 V) and, on the 2 Channel board, disconnect
 *    J4: the Arduino is powered from the computer's USB cable while calibrating.
 * 2. Switch the supply back on and connect a meter, on DC volts, to J2.
 * 3. On a 5 V Arduino, measure VLOGIC (J3 pin 2 to J3 pin 1) and enter it as VLOGIC below. In your
 *    own sketch, use VLOGIC measured the way the Arduino normally runs.
 * 4. Upload this sketch, open the Serial Monitor at 115200 baud with "Newline" line endings,
 *    and type each meter reading when asked. A reading is asked for again only if it does not
 *    fit: outside 120 % of the expected range, or a clear outlier among 3 or more readings.
 */
#include <PinGoblin_LM5176.h>

const int EN_PIN = 7;
const float VLOGIC = 5.0;  // the voltage on VLOGIC, measured now (3.3 on a 3.3 V board)

const float SEQUENCE[] = {8.0, 29.0, 20.0, 13.0};  // the order of the suggested settings

LM5176PowerBoard board(EN_PIN, VLOGIC);
float settings[LM5176_MAX_CAL_POINTS];
float readings[LM5176_MAX_CAL_POINTS];
uint8_t count = 0;
uint8_t confirmed = 0;

String typeLine() {
  while (!Serial.available()) {
    board.poll();
    delay(100);
  }
  String text = Serial.readStringUntil('\n');
  text.trim();
  text.replace(',', '.');
  return text;
}

// Set the output channel to a nominal setting (calibration off) and ask for the meter reading.
float measure(float setting, bool again) {
  board.clearCalibration();
  board.enable(setting);
  delay(2000);
  while (true) {
    Serial.print(F("Set to "));
    Serial.print(setting, 0);
    Serial.println(again ? F(" V again. Check the meter and type the reading (V):")
                         : F(" V. Type the meter reading (V) and press Enter:"));
    float v = typeLine().toFloat();
    if (v > 1.0) return v;
    Serial.println(F("Type the reading as a number, for example 20.04"));
  }
}

bool farFromOthers(float v) {
  for (uint8_t i = 0; i < count; i++)
    if (fabs(v - settings[i]) < 3.0) return false;
  return true;
}

float nextSetting() {
  for (uint8_t i = 0; i < sizeof(SEQUENCE) / sizeof(SEQUENCE[0]); i++)
    if (farFromOthers(SEQUENCE[i])) return SEQUENCE[i];
  // then the middle of the widest gap between 6 V, the readings taken and 30 V
  float edges[LM5176_MAX_CAL_POINTS + 2];
  uint8_t m = 0;
  edges[m++] = 6;
  for (uint8_t j = 0; j < count; j++) edges[m++] = settings[j];
  edges[m++] = 30;
  for (uint8_t a = 1; a < m; a++)
    for (uint8_t b = a; b > 0 && edges[b] < edges[b - 1]; b--) {
      float t = edges[b]; edges[b] = edges[b - 1]; edges[b - 1] = t;
    }
  float best = 0, mid = 18;
  for (uint8_t i = 0; i + 1 < m; i++) {
    if (edges[i + 1] - edges[i] > best) {
      best = edges[i + 1] - edges[i];
      mid = floor((edges[i] + edges[i + 1]) / 2 + 0.5);
    }
  }
  return mid;
}

// Ask again for flagged readings, up to three times; a repeat that matches confirms the reading.
// Returns the readings still flagged.
uint8_t checkReadings() {
  uint8_t flags = 0;
  for (uint8_t pass = 0; pass < 3; pass++) {
    flags = board.screenCalibration(settings, readings, count, confirmed);
    if (flags == 0) return 0;
    for (uint8_t i = 0; i < count; i++) {
      if (!(flags & (1 << i))) continue;
      Serial.print(F("Check: the "));
      Serial.print(settings[i], 0);
      Serial.print(F(" V reading, "));
      Serial.print(readings[i], 3);
      Serial.println(F(" V, does not fit."));
      float again = measure(settings[i], true);
      if (fabs(again - readings[i]) <= 0.03 + 0.001 * fabs(again)) confirmed |= (uint8_t)(1 << i);
      else readings[i] = again;
    }
  }
  return board.screenCalibration(settings, readings, count, confirmed);
}

void addReading(float setting) {
  settings[count] = setting;
  readings[count] = measure(setting, false);
  count++;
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
  Serial.println(F("Output channel calibration. Disconnect the load from J2 and connect a meter (DC volts) to J2."));
  Serial.println(F("Only the meter may be connected to J2: calibration switches it on at up to 29 V."));
  Serial.println(F("Type Y when only the meter is connected:"));
  String answer = typeLine();
  if (!answer.equalsIgnoreCase("y") && !answer.equalsIgnoreCase("yes")) {
    Serial.println(F("Calibration not started. Disconnect everything except the meter from J2, then reset the Arduino."));
    return;
  }
  addReading(SEQUENCE[0]);
  addReading(SEQUENCE[1]);
  while (true) {
    uint8_t left = checkReadings();
    if (left) {
      // still flagged after three tries: leave those readings out
      uint8_t m = 0;
      for (uint8_t i = 0; i < count; i++) {
        if (left & (1 << i)) {
          Serial.print(F("The "));
          Serial.print(settings[i], 0);
          Serial.println(F(" V reading is left out."));
          continue;
        }
        settings[m] = settings[i];
        readings[m] = readings[i];
        m++;
      }
      count = m;
      confirmed = 0xFF;  // the readings left have been checked
    }
    if (count < 2 || !board.setCalibration(settings, readings, count, confirmed)) {
      Serial.println(F("Readings rejected: check that no load is connected and the meter is on DC volts at J2,"));
      Serial.println(F("then reset the Arduino to try again"));
      board.disable();
      return;
    }
    Serial.print(F("Saved, "));
    Serial.print(count);
    Serial.println(count == 2 ? F(" readings: the output is within about +/-0.09 V.")
                              : F(" readings: the output is within about +/-0.06 V."));
    if (count >= LM5176_MAX_CAL_POINTS) break;
    float v = nextSetting();
    Serial.print(F("Add a reading to improve accuracy? Enter for "));
    Serial.print(v, 0);
    Serial.println(F(" V, another voltage, or D when done:"));
    String text = typeLine();
    if (text.equalsIgnoreCase("d")) break;
    if (text.length() > 0) {
      float own = text.toFloat();
      if (own < 6.0 || own > 30.0 || !farFromOthers(own)) {
        Serial.println(F("Choose a voltage from 6 to 30 V, at least 3 V from the readings taken"));
        continue;
      }
      v = own;
    }
    addReading(v);
  }
  board.disable();
  Serial.println(F("Done. The output channel is off. Paste these lines into your sketch, after board.begin():"));
  Serial.println();
  Serial.print(F("  const float CAL_SETTINGS[] = {"));
  for (uint8_t i = 0; i < count; i++) {
    Serial.print(settings[i], 1);
    Serial.print(i + 1 < count ? F(", ") : F("};\n"));
  }
  Serial.print(F("  const float CAL_READINGS[] = {"));
  for (uint8_t i = 0; i < count; i++) {
    Serial.print(readings[i], 3);
    Serial.print(i + 1 < count ? F(", ") : F("};\n"));
  }
  Serial.print(F("  board.setCalibration(CAL_SETTINGS, CAL_READINGS, "));
  Serial.print(count);
  Serial.println(F(", 0xFF);   // 0xFF: these readings were checked when they were taken"));
}

void loop() {
  board.poll();
  delay(1000);
}
