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

uint8_t TwoWire::endTransmission() {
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
