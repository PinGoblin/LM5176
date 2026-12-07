/*
 * PinGoblin LM5176 power board: Arduino library. MIT licence. Copyright (c) 2026 PinGoblin.
 */
#include "PinGoblin_LM5176.h"

#include <math.h>

/* Out-of-class definitions, needed before C++17 when a constant is passed by reference. */
#if __cplusplus < 201703L
constexpr float LM5176PowerBoard::VREF;
constexpr float LM5176PowerBoard::R_UP;
constexpr float LM5176PowerBoard::R_DOWN;
constexpr float LM5176PowerBoard::R_INJ;
constexpr float LM5176PowerBoard::V_MIN;
constexpr float LM5176PowerBoard::V_MAX;
constexpr float LM5176PowerBoard::VLOGIC_MIN;
constexpr float LM5176PowerBoard::VLOGIC_MAX;
constexpr uint16_t LM5176PowerBoard::CODE_MAX;
constexpr uint8_t LM5176PowerBoard::ADDRESS;
constexpr uint8_t LM5176PowerBoard::ADDRESS_ALT;
constexpr uint32_t LM5176PowerBoard::EEPROM_INTERVAL_MS;
constexpr uint8_t LM5176PowerBoard::DISPLAY_ADDRESS;
#endif

namespace {

const uint8_t CMD_WRITE_DAC = 0x40;         /* DAC register only, power-down bits 00 */
const uint8_t CMD_WRITE_DAC_EEPROM = 0x60;  /* DAC register and EEPROM, power-down bits 00 */
const uint16_t EEPROM_TIMEOUT_MS = 100;     /* datasheet maximum write time is 50 ms */
const float TOL = 1e-4f;

#if PINGOBLIN_LM5176_HOST_3V3
const char MSG_VLOGIC[] PROGMEM =
    "LM5176: this board's GPIO is 3.3 V: connect VLOGIC (J3 pin 2) to its 3.3V pin and pass vlogic 3.3";
#else
const char MSG_VLOGIC[] PROGMEM =
    "LM5176: vlogic must be the voltage on VLOGIC (J3 pin 2), 3.0-5.5 V: 5.0 on a 5 V Arduino, 3.3 on a 3.3 V board";
#endif
const char MSG_RANGE[] PROGMEM = "LM5176: setVoltage() accepts 6.0 to 30.0 V; nothing was changed";
const char MSG_NO_EN[] PROGMEM =
    "LM5176: Channel B cannot be switched on: pass the pin wired to EN_B (J3 pin 5) to LM5176PowerBoard";
const char MSG_NO_SETPOINT[] PROGMEM =
    "LM5176: no Channel B voltage has been set on this board yet: call setVoltage() first, or enable(volts)";
const char MSG_NOT_FOUND[] PROGMEM =
    "LM5176 E1: setpoint DAC (0x60) not answering: check VLOGIC (J3 pin 2) and SDA/SCL (J3 pins 3 and 4). "
    "Channel B is off and restarts automatically when the DAC answers";
const char MSG_OTHER_ADDRESS[] PROGMEM =
    "LM5176: no DAC at this board's address, but one answers at the other address (0x60/0x61): the ADDR "
    "jumper (JP1) does not match the program. Leave it open for 0x60 or bridge it for 0x61, or change "
    "the address passed to LM5176PowerBoard. Channel B stays off";
const char MSG_STATE[] PROGMEM =
    "LM5176 E2: the DAC does not hold the setpoint. Channel B is off and restarts automatically once it does";
const char MSG_STUCK[] PROGMEM =
    "LM5176: the DAC is stuck in a power-down mode. Channel B stays off: contact PinGoblin support";
const char MSG_EEPROM[] PROGMEM =
    "LM5176 A1: the setpoint could not be stored for the next power-up. Channel B keeps running; "
    "the write is retried in 10 minutes";

const char MSG_BRIGHTNESS[] PROGMEM = "LM5176: display brightness must be 0.5-5.0 mA. Nothing was changed";

/* Setpoint display (AW9523B). Dimming registers of segments a-g:
 * tens digit on P1_0-P1_6, units digit on P0_0-P0_6. */
const uint8_t DISP_TENS[7] = {0x20, 0x21, 0x22, 0x23, 0x2C, 0x2D, 0x2E};
const uint8_t DISP_UNITS[7] = {0x24, 0x25, 0x26, 0x27, 0x28, 0x29, 0x2A};
const uint8_t DISP_DIGITS[10] = {0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F};
const uint8_t DISP_A = 0x77, DISP_E = 0x79;   /* letters for the fault codes */
const uint32_t DISPLAY_FRAME_MS = 1000;       /* fault code and setpoint alternate, 1 s each */

inline const __FlashStringHelper *fs(const char *p) { return reinterpret_cast<const __FlashStringHelper *>(p); }

}  // namespace

LM5176PowerBoard::LM5176PowerBoard(int enPin, float vlogic, TwoWire &wire, uint8_t address)
    : wire_(wire), enPin_(enPin), vlogic_(vlogic), address_(address) {}

/* ------------------------------------------------------------------ conversions */

float LM5176PowerBoard::voltageForCode(uint16_t code, float vlogic) {
  float vdac = code * vlogic / 4096.0f;
  return VREF + R_UP * (VREF / R_DOWN + (VREF - vdac) / R_INJ);
}

uint16_t LM5176PowerBoard::codeForVoltage(float volts, float vlogic) {
  if (isnan(volts) || volts < V_MIN) volts = V_MIN;
  if (volts > V_MAX) volts = V_MAX;
  float vdac = VREF - R_INJ * ((volts - VREF) / R_UP - VREF / R_DOWN);
  float x = vdac * 4096.0f / vlogic;
  long c = (x <= 0.0f) ? 0 : (long)(x + 0.5f);  /* round to nearest; lroundf is missing on some cores */
  if (c > CODE_MAX) c = CODE_MAX;
  uint16_t code = (uint16_t)c;
  /* One step inwards at the ends, so the nominal voltage never leaves 6.0-30.0 V. */
  while (code < CODE_MAX && voltageForCode(code, vlogic) > V_MAX + TOL) code++;
  while (code > 0 && voltageForCode(code, vlogic) < V_MIN - TOL) code--;
  return code;
}

float LM5176PowerBoard::setpoint() const { return voltageForCode(code_, vlogic_); }
float LM5176PowerBoard::savedSetpoint() const { return voltageForCode(savedCode_, vlogic_); }

bool LM5176PowerBoard::inRange(uint16_t code) const {
  float v = voltageForCode(code, vlogic_);
  return v >= V_MIN - 0.01f && v <= V_MAX + 0.01f;
}

/* ------------------------------------------------------------------ commands */

bool LM5176PowerBoard::begin(bool startWire) {
  lastError_ = LM5176_OK;
  message_ = nullptr;
  if (isnan(vlogic_) || vlogic_ < VLOGIC_MIN || vlogic_ > VLOGIC_MAX) {
    setError(LM5176_CONFIG, fs(MSG_VLOGIC));
    return false;
  }
  if (enPin_ >= 0) {
    digitalWrite(enPin_, LOW);
    pinMode(enPin_, OUTPUT);
    digitalWrite(enPin_, LOW);
  }
  enLevel_ = false;
  if (startWire && !wireStarted_) wire_.begin();
  wireStarted_ = true;
  started_ = true;
  return adopt();
}

bool LM5176PowerBoard::setVoltage(float volts, LM5176Save save) {
  lastError_ = LM5176_OK;
  message_ = nullptr;
  if (isnan(volts) || volts < V_MIN - TOL || volts > V_MAX + TOL) {
    setError(LM5176_CONFIG, fs(MSG_RANGE));
    return false;
  }
  if (!start()) return false;
  if (!writeCode(codeForVoltage(volts, vlogic_))) return false;
  if (enLevel_ && displayFound_ == 1) showDisplay();
  int8_t r = 0;
  if (save == LM5176_SAVE_NOW) r = doSave();
  else if (save == LM5176_SAVE_AUTO) r = maybeSave();
  return r >= 0;
}

bool LM5176PowerBoard::enable(float volts) {
  if (!setVoltage(volts)) {
    if (lastError_ != LM5176_EEPROM_WRITE) return false;  /* the voltage is set; carry on */
  }
  return enable();
}

bool LM5176PowerBoard::enable() {
  LM5176Fault saveFault = (fault_ == LM5176_EEPROM_WRITE) ? LM5176_EEPROM_WRITE : LM5176_OK;
  lastError_ = LM5176_OK;
  message_ = nullptr;
  if (enPin_ < 0) {
    setError(LM5176_CONFIG, fs(MSG_NO_EN));
    return false;
  }
  if (!start() || !verify()) return false;
  if (!inRange(code_)) {
    setError(LM5176_CONFIG, fs(MSG_NO_SETPOINT));
    return false;
  }
  switchOutput(true);
  wantOn_ = true;
  fault_ = saveFault;
  if (fault_ == LM5176_OK) reported_ = nullptr;
  return true;
}

void LM5176PowerBoard::disable() {
  wantOn_ = false;
  switchOutput(false);
}

LM5176Fault LM5176PowerBoard::poll() {
  LM5176Fault prev = fault_;
  if (!started_) {
    start();
    return fault_;
  }
  if (!adopted_) {
    adopt();
    if (!adopted_) return fault_;
  }
  LM5176DacStatus s;
  if (!readRetry(s)) {
    holdOff(LM5176_DAC_NOT_FOUND, notFoundMessage());
    return fault_;
  }
  if (s.code != code_ || s.pd != 0) {
    if (!writeCode(code_)) return fault_;
    if (!readStatus(s)) {
      holdOff(LM5176_DAC_NOT_FOUND, notFoundMessage());
      return fault_;
    }
  }
  if (wantOn_ && !enLevel_) switchOutput(true);
  else if (enLevel_ && displayFound_ == 1 && !displayOk_) startDisplay();
  savedCode_ = s.eepromCode;
  fault_ = (prev == LM5176_EEPROM_WRITE && code_ != savedCode_) ? LM5176_EEPROM_WRITE : LM5176_OK;
  int8_t r = maybeSave();
  if (r > 0) fault_ = LM5176_OK;
  if (fault_ == LM5176_OK) reported_ = nullptr;
  tickDisplay(prev);
  return fault_;
}

bool LM5176PowerBoard::save() {
  lastError_ = LM5176_OK;
  message_ = nullptr;
  if (!start()) return false;
  return doSave() > 0;
}

bool LM5176PowerBoard::readDac(LM5176DacStatus &out) {
  if (!started_ && !start()) return false;
  return readStatus(out);
}

/* ------------------------------------------------------------------ internals */

bool LM5176PowerBoard::start() {
  if (!started_) return begin(true);
  if (!adopted_) return adopt();
  return true;
}

/* Take the DAC's present code and EEPROM code as the library's record, repairing a power-down mode. */
bool LM5176PowerBoard::adopt() {
  LM5176DacStatus s;
  if (!readRetry(s)) {
    holdOff(LM5176_DAC_NOT_FOUND, notFoundMessage());
    return false;
  }
  if (s.poweredDown()) {
    uint16_t safe = inRange(s.eepromCode) ? s.eepromCode : CODE_MAX;
    if (!writeCommand(CMD_WRITE_DAC_EEPROM, safe)) {
      holdOff(LM5176_DAC_NOT_FOUND, notFoundMessage());
      return false;
    }
    bool ok = waitReady(s);
    lastSaveMs_ = millis();
    saved_ = true;
    repaired_ = true;
    if (!ok || s.poweredDown() || s.code != safe) {
      holdOff(LM5176_DAC_STATE, fs(MSG_STUCK));
      return false;
    }
  }
  code_ = s.code;
  savedCode_ = s.eepromCode;
  adopted_ = true;
  fault_ = LM5176_OK;
  reported_ = nullptr;
  return true;
}

bool LM5176PowerBoard::readStatus(LM5176DacStatus &s) {
  uint8_t n = wire_.requestFrom(address_, (uint8_t)5);
  if (n != 5) {
    while (wire_.available()) wire_.read();
    return false;
  }
  uint8_t b[5];
  for (uint8_t i = 0; i < 5; i++) b[i] = (uint8_t)wire_.read();
  s.ready = (b[0] & 0x80) != 0;
  s.por = (b[0] & 0x40) != 0;
  s.pd = (b[0] >> 1) & 0x03;
  s.code = ((uint16_t)b[1] << 4) | (b[2] >> 4);
  s.eepromPd = (b[3] >> 5) & 0x03;
  s.eepromCode = ((uint16_t)(b[3] & 0x0F) << 8) | b[4];
  return true;
}

/* The wiring message, or the ADDR-jumper message when a DAC answers at the board's other address. */
const __FlashStringHelper *LM5176PowerBoard::notFoundMessage() {
  if (address_ == ADDRESS || address_ == ADDRESS_ALT) {
    uint8_t other = address_ ^ 1;
    uint8_t n = wire_.requestFrom(other, (uint8_t)5);
    while (wire_.available()) wire_.read();
    if (n == 5) return fs(MSG_OTHER_ADDRESS);
  }
  return fs(MSG_NOT_FOUND);
}

bool LM5176PowerBoard::readRetry(LM5176DacStatus &s) {
  if (readStatus(s)) return true;
  return readStatus(s);  /* one retry: ignore a single disturbed transfer */
}

bool LM5176PowerBoard::writeCommand(uint8_t command, uint16_t code) {
  wire_.beginTransmission(address_);
  wire_.write(command);
  wire_.write((uint8_t)((code >> 4) & 0xFF));
  wire_.write((uint8_t)((code << 4) & 0xF0));
  return wire_.endTransmission() == 0;
}

bool LM5176PowerBoard::waitReady(LM5176DacStatus &s) {
  uint16_t waited = 0;
  while (true) {
    if (!readStatus(s)) return false;
    if (s.ready) return true;
    if (waited >= EEPROM_TIMEOUT_MS) return false;
    delay(5);
    waited += 5;
  }
}

bool LM5176PowerBoard::writeCode(uint16_t code) {
  LM5176DacStatus s;
  if (!writeCommand(CMD_WRITE_DAC, code) || !readStatus(s)) {
    holdOff(LM5176_DAC_NOT_FOUND, notFoundMessage());
    return false;
  }
  if (s.code != code || s.pd != 0) {
    holdOff(LM5176_DAC_STATE, fs(MSG_STATE));
    return false;
  }
  code_ = code;
  savedCode_ = s.eepromCode;
  adopted_ = true;
  return true;
}

bool LM5176PowerBoard::verify() {
  LM5176DacStatus s;
  if (!readRetry(s)) {
    holdOff(LM5176_DAC_NOT_FOUND, notFoundMessage());
    return false;
  }
  if (s.poweredDown() || s.code != code_) {
    holdOff(LM5176_DAC_STATE, fs(MSG_STATE));
    return false;
  }
  return true;
}

/* 1 = written, 0 = nothing to write or not yet due, -1 = failed. */
int8_t LM5176PowerBoard::maybeSave() {
  if (code_ == savedCode_) return 0;
  if (!saved_ || (uint32_t)(millis() - lastSaveMs_) >= EEPROM_INTERVAL_MS) return doSave();
  return 0;
}

int8_t LM5176PowerBoard::doSave() {
  if (code_ == savedCode_) return 0;
  if (!writeCommand(CMD_WRITE_DAC_EEPROM, code_)) {
    holdOff(LM5176_DAC_NOT_FOUND, notFoundMessage());
    return -1;
  }
  LM5176DacStatus s;
  bool ok = waitReady(s);
  lastSaveMs_ = millis();
  saved_ = true;
  if (ok) savedCode_ = s.eepromCode;
  if (!ok || s.eepromCode != code_ || s.eepromPd != 0) {
    fault_ = LM5176_EEPROM_WRITE;  /* Channel B keeps running; retried after the interval */
    setError(LM5176_EEPROM_WRITE, fs(MSG_EEPROM));
    return -1;
  }
  return 1;
}

void LM5176PowerBoard::switchOutput(bool on) {
  if (enPin_ < 0) {
    enLevel_ = false;
    return;
  }
  bool wasOn = enLevel_;
  digitalWrite(enPin_, on ? HIGH : LOW);
  enLevel_ = on;
  if (!on) displayOk_ = false;           /* EN_B low holds the display driver in reset */
  else if (!wasOn) startDisplay();
}

/* ------------------------------------------------------------------ setpoint display */

bool LM5176PowerBoard::setDisplayBrightness(float mA) {
  if (isnan(mA) || mA < 0.5f || mA > 5.0f) {
    setError(LM5176_CONFIG, fs(MSG_BRIGHTNESS));
    return false;
  }
  long step = (long)(mA / 9.25f * 255.0f + 0.5f);
  displayStep_ = (uint8_t)(step < 1 ? 1 : (step > 255 ? 255 : step));
  if (enLevel_ && displayFound_ == 1) showDisplay();
  return true;
}

bool LM5176PowerBoard::displayWrite(uint8_t reg, uint8_t value) {
  wire_.beginTransmission((uint8_t)(DISPLAY_ADDRESS + (address_ & 1)));
  wire_.write(reg);
  wire_.write(value);
  return wire_.endTransmission() == 0;
}

/* Called after EN_B rises: the driver has just left reset, with every output low and the
 * display's power switch (P0_7) off. Set the segments to constant-current mode at zero, then
 * switch the power on and show the setpoint. */
void LM5176PowerBoard::startDisplay() {
  uint8_t addr = (uint8_t)(DISPLAY_ADDRESS + (address_ & 1));
  bool ok = false;
  wire_.beginTransmission(addr);
  wire_.write((uint8_t)0x10);
  if (wire_.endTransmission() == 0 && wire_.requestFrom(addr, (uint8_t)1) == 1 && wire_.read() == 0x23) {
    ok = displayWrite(0x12, 0x80) && displayWrite(0x13, 0x00) && displayWrite(0x11, 0x03);
    for (uint8_t r = 0x20; ok && r <= 0x2F; r++) ok = displayWrite(r, 0);
    ok = ok && displayWrite(0x02, 0x00);
  }
  if (ok) displayFound_ = 1;
  else if (displayFound_ < 0) displayFound_ = 0;  /* no display: checked again at the next switch-on */
  displayOk_ = ok;
  frame_ = 0;
  frameMs_ = millis();
  if (ok) showDisplay();
}

const char *LM5176PowerBoard::faultCodeOf(LM5176Fault f) {
  switch (f) {
    case LM5176_DAC_NOT_FOUND: return "E1";
    case LM5176_DAC_STATE: return "E2";
    case LM5176_EEPROM_WRITE: return "A1";
    default: return nullptr;
  }
}

/* Called by poll(): restart the cycle when the fault changes, otherwise advance it once a second
 * while a non-fatal fault code alternates with the setpoint. */
void LM5176PowerBoard::tickDisplay(LM5176Fault prev) {
  uint32_t now = millis();
  if (fault_ != prev) {
    frame_ = 0;
  } else if (fault_ == LM5176_EEPROM_WRITE && (uint32_t)(now - frameMs_) >= DISPLAY_FRAME_MS * 95 / 100) {
    frame_ ^= 1;
  } else {
    return;
  }
  frameMs_ = now;
  if (enLevel_ && displayFound_ == 1) showDisplay();
}

/* Show the current item: the fault code on odd frames of a non-fatal fault (frame 0 is the code),
 * otherwise the setpoint rounded to 1 V. Fatal faults switch Channel B off, which blanks the display. */
void LM5176PowerBoard::showDisplay() {
  uint8_t tens = 0, units = 0x40;
  const char *code = faultCodeOf(fault_);
  if (code != nullptr && frame_ == 0) {
    tens = code[0] == 'E' ? DISP_E : DISP_A;
    units = DISP_DIGITS[code[1] - '0'];
  } else {
    long n = (long)(setpoint() + 0.5f);
    if (n >= 0 && n <= 99) {
      tens = (n >= 10) ? DISP_DIGITS[n / 10] : 0;
      units = DISP_DIGITS[n % 10];
    } else {
      tens = 0x40;
    }
  }
  bool ok = true;
  for (uint8_t i = 0; i < 7; i++) {
    ok = displayWrite(DISP_TENS[i], (tens & (1 << i)) ? displayStep_ : 0) && ok;
    ok = displayWrite(DISP_UNITS[i], (units & (1 << i)) ? displayStep_ : 0) && ok;
  }
  displayOk_ = ok;
}

void LM5176PowerBoard::holdOff(LM5176Fault f, const __FlashStringHelper *msg) {
  switchOutput(false);
  fault_ = f;
  setError(f, msg);
}

void LM5176PowerBoard::setError(LM5176Fault f, const __FlashStringHelper *msg) {
  lastError_ = f;
  message_ = msg;
  if (msg != reported_) {
    reported_ = msg;
    if (errorStream_ != nullptr) errorStream_->println(msg);
  }
}
