/*
 * PinGoblin 1 Channel and 2 Channel DC to DC Converters: Arduino library. MIT licence. Copyright (c) 2026 PinGoblin.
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
    "LM5176: the output channel cannot be switched on: pass the pin wired to J3 pin 5 (enable) to LM5176PowerBoard";
const char MSG_NO_SETPOINT[] PROGMEM =
    "LM5176: no output voltage has been set on this board yet: call setVoltage() first, or enable(volts)";
const char MSG_NOT_FOUND[] PROGMEM =
    "LM5176 E1: setpoint DAC (0x60) not answering: check VLOGIC (J3 pin 2) and SDA/SCL (J3 pins 3 and 4). "
    "The output channel is off and restarts automatically when the DAC answers";
const char MSG_OTHER_ADDRESS[] PROGMEM =
    "LM5176: no DAC at this board's address, but one answers at the other address (0x60/0x61): the ADDR "
    "jumper (JP1) does not match the program. Leave it open for 0x60 or bridge it for 0x61, or change "
    "the address passed to LM5176PowerBoard. The output channel stays off";
const char MSG_STATE[] PROGMEM =
    "LM5176 E2: the DAC does not hold the setpoint. Check for another I2C device at the board's address and "
    "keep the I2C wires short and away from the output leads. The output channel is off and restarts automatically "
    "once it does";
const char MSG_STUCK[] PROGMEM =
    "LM5176: the DAC is stuck in a power-down mode. The output channel stays off: contact PinGoblin support";
const char MSG_EEPROM[] PROGMEM =
    "LM5176 A1: the setpoint could not be stored for the next power-up. The output channel keeps running; "
    "the write is retried in 10 minutes";

const char MSG_LIMITED[] PROGMEM =
    "LM5176 A2: this board's highest output voltage (calibrated) is below the setting: it runs at its "
    "highest voltage. Set a lower voltage to clear this";
const char MSG_CAL[] PROGMEM =
    "LM5176: calibration rejected: give 2-6 readings, settings at least 3 V apart and spanning 10 V, each "
    "reading within 2 V of its setting and rising with it. Check the meter (DC volts, at J2) and repeat";
/* Calibration screening, as in the Python library (pingoblin_lm5176/calibration.py). */
const float CAL_MAX_CORRECTION = 2.0f, CAL_MIN_GAP = 3.0f, CAL_MIN_SPAN = 10.0f;
const float CAL_RANGE_FACTOR = 1.2f;   /* asked again outside 120 % of the expected range */
const float CAL_LOO_FACTOR = 0.5f;     /* leave-one-out limit, x (DAC non-linearity + meter counts) */
const float CAL_METER_GAIN = 0.005f, CAL_METER_COUNTS = 0.03f;
const char MSG_CAL_FLAGGED[] PROGMEM =
    "LM5176: calibration rejected: a reading does not fit (see calibrationFlags()). Read the flagged "
    "settings again with no load on J2. Nothing was changed";
const char MSG_CAL_DROPPED[] PROGMEM =
    "LM5176: a calibration reading did not fit and was not used (see calibrationFlags()); calibrated "
    "from the others";

/* Calibration curve a + b t + c t^2, t = (x - 18) / 12. */
static float calCurve(const float *k, float x) {
  float t = (x - 18.0f) / 12.0f;
  return k[0] + t * (k[1] + t * k[2]);
}

/* A line through 2 points; a least-squares quadratic through 3 or more. */
static void calFit(const float *xs, const float *ys, uint8_t n, float *k) {
  float ts[LM5176_MAX_CAL_POINTS];
  for (uint8_t i = 0; i < n; i++) ts[i] = (xs[i] - 18.0f) / 12.0f;
  if (n == 2) {
    k[1] = (ys[1] - ys[0]) / (ts[1] - ts[0]);
    k[0] = ys[0] - k[1] * ts[0];
    k[2] = 0;
    return;
  }
  float sp[5] = {0, 0, 0, 0, 0}, r[3] = {0, 0, 0};
  for (uint8_t i = 0; i < n; i++) {
    float p = 1;
    for (uint8_t j = 0; j < 5; j++) {
      sp[j] += p;
      if (j < 3) r[j] += p * ys[i];
      p *= ts[i];
    }
  }
  float m[3][4] = {{sp[0], sp[1], sp[2], r[0]}, {sp[1], sp[2], sp[3], r[1]}, {sp[2], sp[3], sp[4], r[2]}};
  for (uint8_t i = 0; i < 3; i++) {
    uint8_t piv = i;
    for (uint8_t q = i + 1; q < 3; q++)
      if (fabs(m[q][i]) > fabs(m[piv][i])) piv = q;
    for (uint8_t c = 0; c < 4; c++) {
      float t = m[i][c]; m[i][c] = m[piv][c]; m[piv][c] = t;
    }
    for (uint8_t q = i + 1; q < 3; q++) {
      float f = m[q][i] / m[i][i];
      for (uint8_t c = i; c < 4; c++) m[q][c] -= f * m[i][c];
    }
  }
  for (int8_t i = 2; i >= 0; i--) {
    float v = m[i][3];
    for (uint8_t c = (uint8_t)(i + 1); c < 3; c++) v -= m[i][c] * k[c];
    k[i] = v / m[i][i];
  }
}

/* Least-squares line: slope, intercept and R^2. */
static void calLine(const float *xs, const float *ys, uint8_t n, float *k, float *c, float *r2) {
  float mx = 0, my = 0;
  for (uint8_t i = 0; i < n; i++) {
    mx += xs[i];
    my += ys[i];
  }
  mx /= n;
  my /= n;
  float sxx = 0, sxy = 0, stot = 0;
  for (uint8_t i = 0; i < n; i++) {
    sxx += (xs[i] - mx) * (xs[i] - mx);
    sxy += (xs[i] - mx) * (ys[i] - my);
    stot += (ys[i] - my) * (ys[i] - my);
  }
  *k = sxy / sxx;
  *c = my - *k * mx;
  float sres = 0;
  for (uint8_t i = 0; i < n; i++) {
    float e = ys[i] - (*k * xs[i] + *c);
    sres += e * e;
  }
  *r2 = stot > 0 ? 1.0f - sres / stot : 1.0f;
}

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

float LM5176PowerBoard::setpoint() const { return volts(code_); }
float LM5176PowerBoard::savedSetpoint() const { return volts(savedCode_); }

/* Output voltage of a DAC code: calibrated if there is a calibration. */
float LM5176PowerBoard::volts(uint16_t code) const {
  float v = voltageForCode(code, vlogic_);
  return calN_ ? calCurve(calK_, v) : v;
}

bool LM5176PowerBoard::inRange(uint16_t code) const {
  float v = volts(code);
  return v >= V_MIN - 0.01f && v <= V_MAX + 0.01f;
}

float LM5176PowerBoard::maxVoltage() const {
  float top = volts(0);
  return (calN_ && top < V_MAX) ? top : V_MAX;
}

/* DAC code for a setting in 6-30 V. Calibrated voltage falls as the code rises. */
uint16_t LM5176PowerBoard::codeFor(float v, bool &limited) const {
  limited = false;
  if (!calN_) return codeForVoltage(v, vlogic_);
  if (v > volts(0) + 0.005f) {
    limited = true;
    return 0;
  }
  uint16_t lo = 0, hi = CODE_MAX;
  while (hi - lo > 1) {
    uint16_t mid = (uint16_t)((lo + hi) / 2);
    if (volts(mid) >= v) lo = mid;
    else hi = mid;
  }
  return (fabs(volts(lo) - v) <= fabs(volts(hi) - v)) ? lo : hi;
}

/* Expected output voltage at a setting on an uncalibrated board: every part typical for the
 * average; each datasheet limit as 3 sigma, combined by root-sum-square, for the range. The same
 * figures as the output accuracy table. */
static float calOutput(uint16_t code, float vlogic, const float *p) {
  float vdac = (code * (1 + p[4]) + p[6]) * vlogic / 4096.0f + p[5] * vlogic;
  if (vdac < 0) vdac = 0;
  typedef LM5176PowerBoard B;
  float vref = B::VREF + p[0], ru = B::R_UP * (1 + p[1]), rd = B::R_DOWN * (1 + p[2]), ri = B::R_INJ * (1 + p[3]);
  return vref + ru * (vref / rd + (vref - vdac) / ri);
}

void LM5176PowerBoard::expectedRange(float setting, float *average, float *low, float *high) const {
  const float typ[7] = {0, 0, 0, 0, -0.001f, 0.0002f, 0};
  const float lim[7] = {0.012f, 0.01f, 0.01f, 0.01f, 0.02f, 0.0075f, 14.5f};
  float x = setting < V_MIN ? V_MIN : (setting > V_MAX ? V_MAX : setting);
  uint16_t code = codeForVoltage(x, vlogic_);
  float centre = calOutput(code, vlogic_, typ), var = 0;
  for (uint8_t i = 0; i < 7; i++) {
    float p[7];
    for (uint8_t j = 0; j < 7; j++) p[j] = typ[j];
    p[i] += lim[i];
    float d = (calOutput(code, vlogic_, p) - centre) / 3.0f;
    var += d * d;
  }
  float s3 = 3.0f * sqrt(var);
  *average = centre;
  *low = centre - s3;
  *high = centre + s3;
}

uint8_t LM5176PowerBoard::screenCalibration(const float settings[], const float readings[], uint8_t n,
                                            uint8_t confirmed) const {
  if (n < 2 || n > LM5176_MAX_CAL_POINTS) return 0;
  float xs[LM5176_MAX_CAL_POINTS], ys[LM5176_MAX_CAL_POINTS];
  for (uint8_t i = 0; i < n; i++) {
    xs[i] = voltageForCode(codeForVoltage(settings[i], vlogic_), vlogic_);
    ys[i] = readings[i];
  }
  /* a. outside 120 % of the expected range */
  uint8_t flags = 0;
  for (uint8_t i = 0; i < n; i++) {
    float a, lo, hi;
    expectedRange(xs[i], &a, &lo, &hi);
    float l = a - CAL_RANGE_FACTOR * (a - lo), h = a + CAL_RANGE_FACTOR * (hi - a);
    if (isnan(ys[i]) || ys[i] < l || ys[i] > h) flags |= (uint8_t)(1 << i);
  }
  flags &= (uint8_t)~confirmed;
  if (flags || n < 3) return flags;
  /* b. leave one out: drop each reading, fit a line through the others */
  float base = 14.5f * vlogic_ / 4096.0f * R_UP / R_INJ + CAL_METER_COUNTS;
  float a6, l6, h6, a30, l30, h30;
  expectedRange(6.0f, &a6, &l6, &h6);
  expectedRange(30.0f, &a30, &l30, &h30);
  float slo = ((a30 - CAL_RANGE_FACTOR * (a30 - l30)) - (a6 + CAL_RANGE_FACTOR * (h6 - a6))) / 24.0f - CAL_METER_GAIN;
  float shi = ((a30 + CAL_RANGE_FACTOR * (h30 - a30)) - (a6 - CAL_RANGE_FACTOR * (a6 - l6))) / 24.0f + CAL_METER_GAIN;
  uint8_t over = 0, ok = 0;
  float ss[LM5176_MAX_CAL_POINTS];
  for (uint8_t i = 0; i < n; i++) {
    float rx[LM5176_MAX_CAL_POINTS], ry[LM5176_MAX_CAL_POINTS];
    uint8_t m = 0;
    for (uint8_t j = 0; j < n; j++)
      if (j != i) {
        rx[m] = xs[j];
        ry[m++] = ys[j];
      }
    float k, c, r2;
    calLine(rx, ry, m, &k, &c, &r2);
    float mx = 0;
    for (uint8_t j = 0; j < m; j++) mx += rx[j];
    mx /= m;
    float sxx = 0;
    for (uint8_t j = 0; j < m; j++) sxx += (rx[j] - mx) * (rx[j] - mx);
    float wsum = 0, my = 0, stot = 0;
    for (uint8_t j = 0; j < m; j++) {
      wsum += fabs(1.0f / m + (xs[i] - mx) * (rx[j] - mx) / sxx);
      my += ry[j];
    }
    my /= m;
    ss[i] = 0;
    for (uint8_t j = 0; j < m; j++) {
      float e = ry[j] - (k * rx[j] + c);
      ss[i] += e * e;
      stot += (ry[j] - my) * (ry[j] - my);
    }
    if (fabs(ys[i] - (k * xs[i] + c)) <= CAL_LOO_FACTOR * base * (1.0f + wsum)) continue;
    over |= (uint8_t)(1 << i);
    bool fits = k >= slo && k <= shi;
    if (fits && m >= 3 && r2 < 1.0f - m * (CAL_LOO_FACTOR * base) * (CAL_LOO_FACTOR * base) / stot) fits = false;
    if (fits) ok |= (uint8_t)(1 << i);
  }
  if (!over) return 0;
  /* a clear outlier: the only one whose removal leaves readings that fit, or (4 or more
   * readings) one whose removal fits at least 4 times better than any other's */
  int8_t best = -1, second = -1;
  for (uint8_t i = 0; i < n; i++) {
    if (!(ok & (1 << i))) continue;
    if (best < 0 || ss[i] < ss[best]) {
      second = best;
      best = (int8_t)i;
    } else if (second < 0 || ss[i] < ss[second]) {
      second = (int8_t)i;
    }
  }
  if (best >= 0 && (second < 0 || (n - 1 >= 3 && ss[second] >= 4.0f * ss[best])))
    return (uint8_t)((1 << best) & ~confirmed);
  return (uint8_t)(over & ~confirmed);
}

bool LM5176PowerBoard::setCalibration(const float settings[], const float readings[], uint8_t n, uint8_t confirmed) {
  lastError_ = LM5176_OK;
  message_ = nullptr;
  calFlags_ = 0;
  if (n < 2 || n > LM5176_MAX_CAL_POINTS) {
    setError(LM5176_CONFIG, fs(MSG_CAL));
    return false;
  }
  uint8_t flags = screenCalibration(settings, readings, n, confirmed);
  calFlags_ = flags;
  float xs[LM5176_MAX_CAL_POINTS], ys[LM5176_MAX_CAL_POINTS];
  uint8_t m = 0;
  for (uint8_t i = 0; i < n; i++)
    if (!(flags & (1 << i))) {
      xs[m] = settings[i];
      ys[m++] = readings[i];
    }
  if (flags && (m < 2 || screenCalibration(xs, ys, m) != 0)) {
    setError(LM5176_CONFIG, fs(MSG_CAL_FLAGGED));
    return false;
  }
  if (!applyCalibration(xs, ys, m)) return false;
  if (flags) {
    setError(LM5176_CONFIG, fs(MSG_CAL_DROPPED));   /* a warning: the calibration was made */
    lastError_ = LM5176_OK;
  }
  return true;
}

bool LM5176PowerBoard::applyCalibration(const float settings[], const float readings[], uint8_t n) {
  float xs[LM5176_MAX_CAL_POINTS], ys[LM5176_MAX_CAL_POINTS];
  bool ok = n >= 2 && n <= LM5176_MAX_CAL_POINTS;
  for (uint8_t i = 0; ok && i < n; i++) {
    if (isnan(settings[i]) || isnan(readings[i])) ok = false;
    else {
      xs[i] = voltageForCode(codeForVoltage(settings[i], vlogic_), vlogic_);  /* the setting actually used */
      ys[i] = readings[i];
      if (fabs(ys[i] - xs[i]) > CAL_MAX_CORRECTION) ok = false;
    }
  }
  for (uint8_t i = 1; ok && i < n; i++) {     /* sort by setting */
    for (uint8_t j = i; j > 0 && xs[j] < xs[j - 1]; j--) {
      float t = xs[j]; xs[j] = xs[j - 1]; xs[j - 1] = t;
      t = ys[j]; ys[j] = ys[j - 1]; ys[j - 1] = t;
    }
  }
  for (uint8_t i = 1; ok && i < n; i++)
    if (xs[i] - xs[i - 1] < CAL_MIN_GAP) ok = false;
  if (ok && xs[n - 1] - xs[0] < CAL_MIN_SPAN) ok = false;
  float k[3] = {0, 0, 0};
  if (ok) calFit(xs, ys, n, k);
  float prev = 0.0f;
  for (float x = 3.0f; ok && x <= 31.0f; x += 0.25f) {   /* must rise with the setting */
    float y = calCurve(k, x);
    if (x > 3.0f && y <= prev) ok = false;
    prev = y;
  }
  if (!ok) {
    setError(LM5176_CONFIG, fs(MSG_CAL));
    return false;
  }
  float target = calN_ || inRange(code_) ? setpoint() : -1.0f;
  for (uint8_t i = 0; i < 3; i++) calK_[i] = k[i];
  calN_ = n;
  if (target >= V_MIN - 0.01f && target <= V_MAX + 0.01f && adopted_) {
    return setVoltage(target < V_MIN ? V_MIN : (target > V_MAX ? V_MAX : target));
  }
  return true;
}

void LM5176PowerBoard::clearCalibration() {
  calN_ = 0;
  if (limited_) {
    limited_ = false;
    frame_ = 0;
    frameMs_ = millis();
    if (enLevel_ && displayFound_ == 1) showDisplay();
  }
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
  bool limited = false;
  if (!writeCode(codeFor(volts, limited))) return false;
  if (limited != limited_) {
    limited_ = limited;
    frame_ = 0;
    frameMs_ = millis();
  }
  if (enLevel_ && displayFound_ == 1) showDisplay();
  if (limited) setError(LM5176_SETPOINT_LIMITED, fs(MSG_LIMITED));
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
  bool prevLimited = limited_;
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
  if (fault_ == LM5176_OK && !limited_) reported_ = nullptr;
  tickDisplay(prev, prevLimited);
  return fault();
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
    fault_ = LM5176_EEPROM_WRITE;  /* the output channel keeps running; retried after the interval */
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
  if (!on) displayOk_ = false;           /* a low enable pin holds the display driver in reset */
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

/* Called after the enable pin rises: the driver has just left reset, with every output low and the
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
    case LM5176_SETPOINT_LIMITED: return "A2";
    default: return nullptr;
  }
}

/* Called by poll(): restart the cycle when the fault changes, otherwise advance it once a second
 * while a non-fatal fault code alternates with the setpoint. */
uint8_t LM5176PowerBoard::alertCodes(const char *out[2]) const {
  uint8_t n = 0;
  if (fault_ == LM5176_EEPROM_WRITE) out[n++] = "A1";
  if (limited_) out[n++] = "A2";
  return n;
}

void LM5176PowerBoard::tickDisplay(LM5176Fault prev, bool prevLimited) {
  uint32_t now = millis();
  const char *codes[2];
  uint8_t n = alertCodes(codes);
  if (fault_ != prev || limited_ != prevLimited) {
    frame_ = 0;
  } else if (n > 0 && (uint32_t)(now - frameMs_) >= DISPLAY_FRAME_MS * 95 / 100) {
    frame_ = (uint8_t)((frame_ + 1) % (2 * n));
  } else {
    return;
  }
  frameMs_ = now;
  if (enLevel_ && displayFound_ == 1) showDisplay();
}

/* Show the current item: non-fatal fault codes on even frames, each followed by the setpoint
 * (A1, setpoint, A2, setpoint ...), otherwise the setpoint rounded to 1 V. Fatal faults switch
 * the output channel off, which blanks the display. */
void LM5176PowerBoard::showDisplay() {
  uint8_t tens = 0, units = 0x40;
  const char *codes[2];
  uint8_t n = alertCodes(codes);
  const char *code = (n > 0 && frame_ % 2 == 0) ? codes[(frame_ / 2) % n] : nullptr;
  if (code != nullptr) {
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
