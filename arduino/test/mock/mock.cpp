#include "Arduino.h"
#include "Wire.h"
#include <string.h>

namespace mock {
int pinLevel[64];
int pinModeOf[64];
uint32_t now = 0;
void reset() {
  memset(pinLevel, 0, sizeof pinLevel);
  for (int i = 0; i < 64; i++) pinModeOf[i] = -1;
  now = 1000;
  Wire = TwoWire();
}
}  // namespace mock

void pinMode(int pin, int mode) { mock::pinModeOf[pin] = mode; }
void digitalWrite(int pin, int value) { mock::pinLevel[pin] = value; }
uint32_t millis() { return mock::now; }
void delay(uint32_t ms) { mock::now += ms; }

TwoWire Wire;

bool SimAW9523::answers() {
  bool on = fitted && (rstPin < 0 || mock::pinLevel[rstPin] != 0);
  if (on && !wasOn) reset();
  wasOn = on;
  return on;
}

std::string SimAW9523::text() {
  static const uint8_t tens[7] = {0x20, 0x21, 0x22, 0x23, 0x2C, 0x2D, 0x2E};
  static const uint8_t units[7] = {0x24, 0x25, 0x26, 0x27, 0x28, 0x29, 0x2A};
  static const uint8_t pat[11] = {0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F, 0x40};
  if (!powered()) return "  ";
  std::string out;
  for (int d = 0; d < 2; d++) {
    const uint8_t *r = d == 0 ? tens : units;
    uint8_t mode = d == 0 ? regs[0x13] : regs[0x12];
    uint8_t p = 0;
    for (int i = 0; i < 7; i++) if (regs[r[i]] && !((mode >> i) & 1)) p |= (uint8_t)(1 << i);
    char ch = '?';
    if (p == 0) ch = ' ';
    for (int k = 0; k < 11; k++) if (pat[k] == p) ch = k < 10 ? (char)('0' + k) : '-';
    if (p == 0x77) ch = 'A';
    if (p == 0x79) ch = 'E';
    out += ch;
  }
  return out;
}

uint8_t TwoWire::endTransmission() {
  if (addr_ == 0x5A) {
    if (!disp.answers() || buf_.empty()) return 2;
    disp.ptr = buf_[0];
    for (size_t i = 1; i < buf_.size(); i++) disp.regs[(uint8_t)(disp.ptr + i - 1)] = buf_[i];
    return 0;
  }
  SimMCP4725 *d = sim(addr_);
  if (!d || !d->present) return 2;  /* NACK on address */
  SimMCP4725 &dac = *d;
  if (buf_.size() != 3) return 4;
  bool busy = mock::now < dac.busyUntil;
  uint8_t cmd = buf_[0] & 0xE0;
  uint16_t code = ((uint16_t)buf_[1] << 4) | (buf_[2] >> 4);
  uint8_t pd = (buf_[0] >> 1) & 0x03;
  if (busy) return 0;  /* the chip acknowledges but ignores writes while the EEPROM is busy */
  if (cmd == 0x40) {
    dac.writes++;
    if (!dac.ignoreDacWrites) { dac.code = code; dac.pd = pd; }
  } else if (cmd == 0x60) {
    dac.eepromWrites++;
    dac.code = code; dac.pd = pd;
    if (!dac.eepromBroken) { dac.eepromCode = code; dac.eepromPd = pd; }
    dac.busyUntil = mock::now + 25;
  }
  return 0;
}

uint8_t TwoWire::requestFrom(uint8_t a, uint8_t n) {
  rx_.clear(); pos_ = 0;
  if (a == 0x5A) {
    if (!disp.answers()) return 0;
    for (uint8_t i = 0; i < n; i++) rx_.push_back(disp.regs[(uint8_t)(disp.ptr + i)]);
    return n;
  }
  SimMCP4725 *d = sim(a);
  if (!d || !d->present || n != 5) return 0;
  SimMCP4725 &dac = *d;
  if (dac.failReads > 0) { dac.failReads--; return 0; }
  bool ready = mock::now >= dac.busyUntil;
  rx_.push_back((uint8_t)((ready ? 0x80 : 0) | 0x40 | (dac.pd << 1)));
  rx_.push_back((uint8_t)(dac.code >> 4));
  rx_.push_back((uint8_t)((dac.code & 0x0F) << 4));
  rx_.push_back((uint8_t)((dac.eepromPd << 5) | (dac.eepromCode >> 8)));
  rx_.push_back((uint8_t)(dac.eepromCode & 0xFF));
  return 5;
}
