/*
 * PinGoblin LM5176: Diagnose
 *
 * Checks the board's I2C connection and prints a report to email to PinGoblin support. It never
 * switches the output channel on and never changes its voltage: it only reads the setpoint DAC and
 * rewrites the code the DAC already holds.
 *
 * 1. Upload this sketch with the enable pin wired or not; the output channel stays off.
 * 2. Open the Serial Monitor at 115200 baud with "Newline" line endings and follow the prompts.
 * 3. Copy the report from the Serial Monitor into an email to PinGoblin support, with a photo of
 *    the wiring to J3.
 */
#include <Wire.h>

const uint8_t ADDRESS = 0x60;   // 0x61 if the board's ADDR jumper is bridged
const unsigned long TEST_MS = 30000;

uint8_t found[128];

void waitEnter() {
  while (!Serial.available()) delay(20);
  while (Serial.available()) {
    Serial.read();
    delay(5);
  }
}

uint8_t scanBus(bool print) {
  uint8_t n = 0;
  for (uint8_t a = 0x08; a < 0x78; a++) {
    Wire.beginTransmission(a);
    found[a] = (Wire.endTransmission() == 0);
    if (found[a]) {
      n++;
      if (print) {
        Serial.print(F(" 0x"));
        if (a < 16) Serial.print('0');
        Serial.print(a, HEX);
      }
    }
  }
  if (print && n == 0) Serial.print(F(" none"));
  if (print) Serial.println();
  return n;
}

// Read the DAC: 5 bytes. Returns false if it does not answer.
bool readDac(uint8_t *b) {
  if (Wire.requestFrom(ADDRESS, (uint8_t)5) != 5) return false;
  for (uint8_t i = 0; i < 5; i++) b[i] = Wire.read();
  return true;
}

void setup() {
  Serial.begin(115200);
  while (!Serial) {
  }
  Wire.begin();
  uint8_t problems = 0;
  Serial.println(F("PinGoblin LM5176 diagnostic report (Arduino)"));
  Serial.print(F("Board address 0x"));
  Serial.println(ADDRESS, HEX);
  Serial.println();

  // 1. address conflict
  Serial.println(F("Step 1 of 2: unplug the lead from the board's J3 connector, then press Enter"));
  waitEnter();
  Serial.print(F("1. Bus scan, board unplugged:"));
  scanBus(true);
  bool conflict = found[ADDRESS];
  Serial.println(F("Plug the lead back into J3, then press Enter"));
  waitEnter();
  delay(500);
  Serial.print(F("   Board plugged in:"));
  scanBus(true);
  if (conflict) {
    problems++;
    Serial.println(F("   PROBLEM: another device answers at the board's address with the board unplugged."));
    Serial.println(F("   Bridge the ADDR jumper (JP1) and use the other address, or move the other device."));
  }
  if (!found[ADDRESS]) {
    problems++;
    if (found[ADDRESS ^ 1]) {
      Serial.println(F("   PROBLEM: the board answers at the other address: the ADDR jumper does not match."));
    } else {
      Serial.println(F("   PROBLEM: nothing answers at the board's address: check VLOGIC (J3 pin 2), SDA and SCL."));
    }
  }
  Serial.println();

  // 2. DAC and read-back
  uint8_t b[5];
  Serial.println(F("2. Setpoint DAC"));
  if (!readDac(b)) {
    Serial.println(F("   No answer: read-back test skipped"));
  } else {
    uint16_t code = ((uint16_t)b[1] << 4) | (b[2] >> 4);
    uint8_t pd = (b[0] >> 1) & 3;
    Serial.print(F("   Code "));
    Serial.print(code);
    Serial.print(F(", power-down "));
    Serial.print(pd);
    Serial.print(F(", EEPROM code "));
    Serial.println((((uint16_t)b[3] & 0x0F) << 8) | b[4]);
    Serial.println(F("Step 2 of 2: read-back test, 30 seconds. The output channel is not switched on."));
    unsigned long checks = 0, wrong = 0, errors = 0, t0 = millis();
    while (millis() - t0 < TEST_MS) {
      checks++;
      Wire.beginTransmission(ADDRESS);   // fast write: the same code and mode
      Wire.write((uint8_t)((pd << 4) | (code >> 8)));
      Wire.write((uint8_t)(code & 0xFF));
      if (Wire.endTransmission() != 0 || !readDac(b)) {
        errors++;
      } else if (((((uint16_t)b[1] << 4) | (b[2] >> 4)) != code) || (((b[0] >> 1) & 3) != pd)) {
        wrong++;
      }
      delay(100);
    }
    Serial.print(F("   "));
    Serial.print(checks);
    Serial.print(F(" checks: "));
    Serial.print(wrong);
    Serial.print(F(" wrong read-backs, "));
    Serial.print(errors);
    Serial.println(F(" failed transfers"));
    if (wrong || errors) {
      problems++;
      Serial.println(F("   PROBLEM: transfers failed or read back wrong. Keep the I2C wires under 30 cm, twist"));
      Serial.println(F("   SDA and SCL each with a GND wire, route them away from the output leads, and check J3."));
    }
  }
  Serial.println();
  Serial.println(problems ? F("Result: see the problems above.") : F("Result: no problem found on the I2C connection."));
  Serial.println(F("Send this report to PinGoblin support by email, with a photo of the wiring to J3."));
}

void loop() {}
