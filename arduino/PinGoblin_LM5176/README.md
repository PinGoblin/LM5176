# PinGoblin LM5176: Arduino library

Sets and switches the output channel (6–30 V, 5 A) of the PinGoblin 1 Channel and 2 Channel
DC to DC Converters from an Arduino, and
keeps the board's two-digit display showing the setting.

```cpp
#include <PinGoblin_LM5176.h>

LM5176PowerBoard board(7, 5.0);   // enable pin (J3 pin 5) on pin 7, VLOGIC at 5 V

void setup() {
  Serial.begin(115200);
  board.setErrorStream(&Serial);
  board.begin();
  board.enable(12.0);             // Output channel on at 12 V
}

void loop() {
  board.poll();                   // call about once a second
  delay(1000);
}
```

Installation: <https://pingoblin.github.io/LM5176/guide/installation/>  
Reference: <https://pingoblin.github.io/LM5176/api/reference/arduino/>

MIT licence. Copyright (c) 2026 PinGoblin.
