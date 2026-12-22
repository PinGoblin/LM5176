/*
 * PinGoblin 1 Channel and 2 Channel DC to DC Converters: Arduino library.
 *
 * The output channel (6-30 V, 5 A) is set by the board's MCP4725 DAC (I2C address 0x60) and
 * switched by the enable pin. This library converts volts to DAC codes, checks every write,
 * limits EEPROM wear and recovers from faults by itself. It also keeps the board's two-digit
 * display (AW9523B, I2C address 0x5A) showing the setpoint while the output channel is on.
 *
 * Documentation: https://pingoblin.github.io/LM5176/api/reference/arduino/
 * MIT licence. Copyright (c) 2026 PinGoblin.
 */
#ifndef PINGOBLIN_LM5176_H
#define PINGOBLIN_LM5176_H

#include <Arduino.h>
#include <Wire.h>

#define PINGOBLIN_LM5176_VERSION "0.1.0"

/* Hosts whose GPIO is 3.3 V only. On these, a vlogic setting above 3.6 V is refused. */
#if defined(ARDUINO_ARCH_ESP32) || defined(ARDUINO_ARCH_ESP8266) || defined(ARDUINO_ARCH_RP2040) || \
    defined(ARDUINO_ARCH_SAMD) || defined(ARDUINO_ARCH_SAM) || defined(ARDUINO_ARCH_MBED) ||        \
    defined(ARDUINO_ARCH_STM32) || defined(ARDUINO_ARCH_NRF52) || defined(ARDUINO_ARCH_RENESAS_PORTENTA)
#define PINGOBLIN_LM5176_HOST_3V3 1
#else
#define PINGOBLIN_LM5176_HOST_3V3 0
#endif

/** Faults. NONE, DAC_NOT_FOUND, DAC_STATE and EEPROM_WRITE are reported by fault() and poll();
 *  CONFIG is a programming error reported by lastError() only. */
#define LM5176_MAX_CAL_POINTS 6  /* most calibration readings */

enum LM5176Fault : uint8_t {
  LM5176_OK = 0,             /* no fault */
  LM5176_DAC_NOT_FOUND = 1,  /* the DAC does not answer: output channel held off */
  LM5176_DAC_STATE = 2,      /* the DAC does not hold the setpoint: output channel held off */
  LM5176_EEPROM_WRITE = 3,   /* the setpoint could not be stored for the next power-up: the output channel keeps running */
  LM5176_CONFIG = 4,         /* a call was given a value it cannot use; nothing was changed */
  LM5176_SETPOINT_LIMITED = 5 /* calibrated board set above its highest voltage: runs at that voltage */
};

/** When setVoltage() stores the new setpoint in the DAC's EEPROM. */
enum LM5176Save : uint8_t {
  LM5176_SAVE_AUTO = 0,   /* now if the last EEPROM write was at least 10 minutes ago, otherwise later in poll() */
  LM5176_SAVE_NOW = 1,    /* now, regardless of the 10-minute limit */
  LM5176_SAVE_LATER = 2   /* later, in poll() or save() */
};

/** The five bytes returned by an MCP4725 read, decoded. */
struct LM5176DacStatus {
  bool ready;           /* false while an EEPROM write is in progress */
  bool por;             /* power-on-reset bit: true once VLOGIC is above the reset threshold */
  uint8_t pd;           /* power-down bits of the DAC register, 0 = normal */
  uint16_t code;        /* DAC register, 0-4095: the code the output is set to now */
  uint8_t eepromPd;     /* power-down bits stored in EEPROM */
  uint16_t eepromCode;  /* code stored in EEPROM, loaded at power-up */
  bool poweredDown() const { return pd != 0 || eepromPd != 0; }
};

class LM5176PowerBoard {
 public:
  static constexpr float VREF = 0.800f;      /* LM5176 feedback reference (V), nominal */
  static constexpr float R_UP = 100000.0f;   /* R12, output to FB (ohm) */
  static constexpr float R_DOWN = 3450.0f;   /* R13 + R14, FB to GND (ohm): 3.3 k + 150 (H48) */
  static constexpr float R_INJ = 12000.0f;   /* R15, DAC to FB (ohm) */
  static constexpr float V_MIN = 6.0f;       /* lowest setpoint accepted (V) */
  static constexpr float V_MAX = 30.0f;      /* highest setpoint accepted (V), nominal */
  static constexpr float VLOGIC_MIN = 3.0f;  /* lowest vlogic accepted (V) */
#if PINGOBLIN_LM5176_HOST_3V3
  static constexpr float VLOGIC_MAX = 3.6f;  /* this host's GPIO is 3.3 V only */
#else
  static constexpr float VLOGIC_MAX = 5.5f;  /* MCP4725 supply maximum */
#endif
  static constexpr uint16_t CODE_MAX = 4095;
  static constexpr uint8_t ADDRESS = 0x60;      /* ADDR jumper open (as supplied) */
  static constexpr uint8_t ADDRESS_ALT = 0x61;  /* ADDR jumper bridged: a second board on the same bus */
  static constexpr uint32_t EEPROM_INTERVAL_MS = 600000UL;  /* shortest time between EEPROM writes */
  static constexpr uint8_t DISPLAY_ADDRESS = 0x5A;  /* setpoint display: 0x5A, or 0x5B with ADDR bridged */

  /**
   * enPin:   the Arduino pin wired to the board's enable pin (J3 pin 5), or -1 if not wired (the output channel then cannot be switched on).
   * vlogic:  the voltage on VLOGIC (J3 pin 2): the host's logic supply, 5.0 on a 5 V Arduino or 3.3 on a 3.3 V board.
   *          It powers the DAC, so it scales the setpoint. Pass a measured value for best accuracy.
   * wire:    the I2C bus (default Wire).
   * address: 0x60 with the board's ADDR jumper open (as supplied), 0x61 with it bridged.
   */
  LM5176PowerBoard(int enPin, float vlogic, TwoWire &wire = Wire, uint8_t address = ADDRESS);

  /** Drive the enable pin low, start the I2C bus and check the DAC. Returns false on a fault (see lastError()).
   *  Pass false if your sketch has already started Wire itself (for example with custom pins). */
  bool begin(bool startWire = true);

  /** Set the output voltage, 6.0-30.0 V. Works with the output channel on or off. Returns false on a fault. */
  bool setVoltage(float volts, LM5176Save save = LM5176_SAVE_AUTO);

  /** Switch the output channel on at the present setpoint, or set `volts` first. Returns false on a fault;
   *  the output channel then stays off. */
  bool enable();
  bool enable(float volts);

  /** Switch the output channel off. */
  void disable();

  /** Check the DAC, recover from faults, update the display and write the EEPROM when due.
   *  Call about once a second.
   *  Returns the active fault (LM5176_OK when none). A fault switches the output channel off at once; it is
   *  reported once to the error stream and clears by itself when the cause has gone, and the output channel
   *  then switches back on if it was enabled. */
  LM5176Fault poll();

  /** Store the setpoint in the DAC EEPROM now, if it has changed. Returns true if a write was made. */
  bool save();

  /** Read the DAC directly. Returns false if it did not answer. */
  bool readDac(LM5176DacStatus &out);

  float setpoint() const;        /* setpoint (V) as last written to the DAC: calibrated if calibrated */
  float savedSetpoint() const;   /* setpoint stored in EEPROM (V): the output channel's voltage after the next power-up */

  /** Correct the output channel from meter readings at J2 (no load), taken at `n` (2-6) settings after
   *  clearCalibration(): 8 and 29 V, then 20 and 13 V (or any others) for higher accuracy. A
   *  line is fitted through 2 readings, a least-squares quadratic through 3 or more. The readings
   *  are screened first (see screenCalibration()): a flagged reading is left out if the others
   *  still span 10 V. The Calibrate example takes the readings and prints the line to paste into
   *  setup(), after begin(). Returns false (LM5176_CONFIG) if the readings are rejected; the
   *  previous calibration stays. */
  bool setCalibration(const float settings[], const float readings[], uint8_t n, uint8_t confirmed = 0);
  /** Check readings without applying them. Returns a bit for each reading to take again
   *  (bit 0 = settings[0]): (a) outside 120 % of the expected range at its setting, or (b) with 3
   *  or more readings, a clear outlier in the leave-one-out test (drop each reading, fit a line
   *  through the others: its error is above the limit and the others fit together). When the
   *  test cannot tell which reading is wrong, every reading over the limit is flagged. Readings
   *  whose bit is set in `confirmed` (read again with the same result) are never flagged. */
  uint8_t screenCalibration(const float settings[], const float readings[], uint8_t n,
                            uint8_t confirmed = 0) const;
  /** Expected output voltage at a setting on an uncalibrated board, as in the accuracy table:
   *  the average, and the range that holds almost every board (99.7 %). */
  void expectedRange(float setting, float *average, float *low, float *high) const;
  /** The readings flagged by the last setCalibration(), one bit each. */
  uint8_t calibrationFlags() const { return calFlags_; }
  /** Remove the calibration: the output channel uses nominal part values. The output does not change. */
  void clearCalibration();
  bool calibrated() const { return calN_ > 0; }
  /** Highest output voltage this board reaches (V): 30.0, or lower on a calibrated board that
   *  tops out below 30 V. A higher setVoltage() runs at this voltage and reports A2. */
  float maxVoltage() const;
  bool enabled() const { return wantOn_; }
  bool outputOn() const { return enLevel_; }
  bool eepromPending() const { return code_ != savedCode_; }
  bool repaired() const { return repaired_; }
  LM5176Fault fault() const { return fault_ != LM5176_OK ? fault_ : (limited_ ? LM5176_SETPOINT_LIMITED : LM5176_OK); }
  /** The active fault's two-character code ("E1", "E2", "A1" or "A2"), or nullptr when there is none.
   *  E codes switch the output channel off; A codes leave it running and alternate with the setpoint on the display. */
  const char *faultCode() const { return faultCodeOf(fault()); }
  static const char *faultCodeOf(LM5176Fault f);
  LM5176Fault lastError() const { return lastError_; }
  float vlogic() const { return vlogic_; }

  /** The setpoint display answered at its last update. false until the output channel has been switched on
   *  once, while it is off, or if the board has no display. A display that stops answering is
   *  retried by poll(); the output channel is not affected. */
  bool displayOk() const { return displayOk_; }

  /** Display segment current, 0.5-5.0 mA (default 1.5). Takes effect at the next update.
   *  Returns false (LM5176_CONFIG) if out of range. */
  bool setDisplayBrightness(float mA);

  /** The message for the last error: its cause and what to do. Empty when there is none. */
  const __FlashStringHelper *lastErrorMessage() const { return message_; }

  /** Print each new fault once, with its cause and action, to `out` (for example Serial).
   *  Pass nullptr to stop. Call Serial.begin() first. */
  void setErrorStream(Print *out) { errorStream_ = out; }

  static float voltageForCode(uint16_t code, float vlogic);
  /** DAC code for a voltage. `volts` is clamped to 6.0-30.0 V. */
  static uint16_t codeForVoltage(float volts, float vlogic);

 private:
  bool start();
  bool adopt();
  bool readRetry(LM5176DacStatus &s);
  const __FlashStringHelper *notFoundMessage();
  bool readStatus(LM5176DacStatus &s);
  bool writeCommand(uint8_t command, uint16_t code);
  bool waitReady(LM5176DacStatus &s);
  bool writeCode(uint16_t code);
  bool verify();
  int8_t maybeSave();
  int8_t doSave();
  bool inRange(uint16_t code) const;
  float volts(uint16_t code) const;
  uint16_t codeFor(float volts, bool &limited) const;
  uint8_t alertCodes(const char *out[2]) const;
  bool applyCalibration(const float settings[], const float readings[], uint8_t n);
  void switchOutput(bool on);
  void holdOff(LM5176Fault f, const __FlashStringHelper *msg);
  void setError(LM5176Fault f, const __FlashStringHelper *msg);
  bool displayWrite(uint8_t reg, uint8_t value);
  void startDisplay();
  void showDisplay();
  void tickDisplay(LM5176Fault prev, bool prevLimited);

  TwoWire &wire_;
  int enPin_;
  float vlogic_;
  uint8_t address_;
  uint16_t code_ = CODE_MAX;
  uint16_t savedCode_ = CODE_MAX;
  bool wantOn_ = false;
  bool enLevel_ = false;
  bool repaired_ = false;
  bool started_ = false;         /* begin() has run */
  bool wireStarted_ = false;
  bool adopted_ = false;         /* code_ and savedCode_ hold the DAC's values */
  bool saved_ = false;           /* an EEPROM write has been made since begin() */
  uint32_t lastSaveMs_ = 0;
  LM5176Fault fault_ = LM5176_OK;
  LM5176Fault lastError_ = LM5176_OK;
  const __FlashStringHelper *message_ = nullptr;
  const __FlashStringHelper *reported_ = nullptr;
  Print *errorStream_ = nullptr;
  int8_t displayFound_ = -1;     /* -1 not yet known, 0 no display, 1 found */
  bool displayOk_ = false;
  uint8_t displayStep_ = 41;     /* dimming step: 1.5 mA of 9.25 mA full scale */
  uint8_t frame_ = 0;            /* even: a non-fatal fault code, odd: the setpoint, while they alternate */
  float calK_[3] = {0, 0, 0};    /* calibration curve a + b t + c t^2, t = (nominal - 18) / 12 */
  uint8_t calFlags_ = 0;         /* readings flagged by the last setCalibration() */
  uint8_t calN_ = 0;             /* number of calibration points, 0 when not calibrated */
  bool limited_ = false;         /* set above maxVoltage(): running at it (A2) */
  uint32_t frameMs_ = 0;
};

#endif
