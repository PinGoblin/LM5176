/* TwoWire with a simulated MCP4725 at 0x60, for desktop tests. */
#ifndef MOCK_WIRE_H
#define MOCK_WIRE_H
#include "Arduino.h"

struct SimMCP4725 {
  bool present = true;
  uint16_t code = 4095, eepromCode = 4095;
  uint8_t pd = 0, eepromPd = 0;
  uint32_t busyUntil = 0;
  bool eepromBroken = false;   /* EEPROM writes do not stick */
  bool ignoreDacWrites = false;
  int failReads = 0;           /* fail the next N reads */
  int writes = 0, eepromWrites = 0;
};

class TwoWire {
 public:
  SimMCP4725 dac;    /* at 0x60 */
  SimMCP4725 dac2;   /* at 0x61; absent unless a test sets dac2.present */
  TwoWire() { dac2.present = false; }
  int begins = 0;
  void begin() { begins++; }
  void beginTransmission(uint8_t a) { addr_ = a; buf_.clear(); }
  size_t write(uint8_t b) { buf_.push_back(b); return 1; }
  uint8_t endTransmission();
  uint8_t requestFrom(uint8_t a, uint8_t n);
  int available() { return (int)(rx_.size() - pos_); }
  int read() { return pos_ < rx_.size() ? rx_[pos_++] : -1; }
 private:
  uint8_t addr_ = 0;
  SimMCP4725 *sim(uint8_t a) { return a == 0x60 ? &dac : (a == 0x61 ? &dac2 : nullptr); }
  std::vector<uint8_t> buf_, rx_;
  size_t pos_ = 0;
};
extern TwoWire Wire;
#endif
