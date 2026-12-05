/* Minimal Arduino core for desktop tests of the PinGoblin LM5176 library. */
#ifndef MOCK_ARDUINO_H
#define MOCK_ARDUINO_H
#include <stdint.h>
#include <stddef.h>
#include <math.h>
#include <string>
#include <vector>

#define PROGMEM
#define HIGH 1
#define LOW 0
#define OUTPUT 1
#define INPUT 0
class __FlashStringHelper;
#define F(s) (reinterpret_cast<const __FlashStringHelper *>(s))

void pinMode(int pin, int mode);
void digitalWrite(int pin, int value);
uint32_t millis();
void delay(uint32_t ms);

class Print {
 public:
  std::vector<std::string> lines;
  size_t println(const __FlashStringHelper *s) {
    lines.push_back(reinterpret_cast<const char *>(s));
    return 1;
  }
};

/* Test hooks */
namespace mock {
extern int pinLevel[64];
extern int pinModeOf[64];
extern uint32_t now;
void reset();
}
#endif
