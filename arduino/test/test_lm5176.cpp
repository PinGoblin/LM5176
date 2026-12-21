/* Desktop tests for the PinGoblin LM5176 Arduino library, against a simulated MCP4725.
 *   make -C arduino/test
 */
#include <stdio.h>
#include <string>

#include "PinGoblin_LM5176.h"

static int failures = 0, checks = 0;
#define CHECK(cond)                                                       \
  do {                                                                    \
    checks++;                                                             \
    if (!(cond)) {                                                        \
      failures++;                                                         \
      printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);              \
    }                                                                     \
  } while (0)
#define NEAR(a, b, tol) CHECK(fabs((double)(a) - (double)(b)) <= (tol))

static const int EN = 7;
typedef LM5176PowerBoard B;

static bool printed(Print &p, const char *fragment) {
  for (auto &l : p.lines)
    if (l.find(fragment) != std::string::npos) return true;
  return false;
}

static void test_conversions() {
  /* Same results as the Python library (pingoblin_lm5176.board) */
  CHECK(B::codeForVoltage(12.0f, 3.3f) == 2779);
  CHECK(B::codeForVoltage(24.0f, 3.3f) == 991);
  CHECK(B::codeForVoltage(6.0f, 3.3f) == 3672);
  CHECK(B::codeForVoltage(30.0f, 3.3f) == 98);
  CHECK(B::codeForVoltage(12.0f, 5.0f) == 1834);
  CHECK(B::codeForVoltage(24.0f, 5.0f) == 654);
  CHECK(B::codeForVoltage(6.0f, 5.0f) == 2423);   /* rounded inwards, to stay within 6-30 V */
  CHECK(B::codeForVoltage(30.0f, 5.0f) == 65);
  NEAR(B::voltageForCode(991, 3.3f), 24.0016, 0.002);
  /* Every 0.1 V from 6 to 30 V lands within half a code step, and never outside 6-30 V */
  const float vls[] = {3.0f, 3.3f, 5.0f, 5.5f};
  for (float vl : vls) {
    float half = vl / 4096.0f * B::R_UP / B::R_INJ / 2.0f + 1e-3f;
    for (int i = 60; i <= 300; i++) {
      float v = i / 10.0f;
      float got = B::voltageForCode(B::codeForVoltage(v, vl), vl);
      NEAR(got, v, (i == 60 || i == 300) ? 2 * half : half);  /* one step inwards at the ends */
      CHECK(got >= B::V_MIN - 1e-3f && got <= B::V_MAX + 1e-3f);
    }
  }
  /* Out-of-range input is clamped */
  CHECK(B::codeForVoltage(40.0f, 5.0f) == B::codeForVoltage(30.0f, 5.0f));
  CHECK(B::codeForVoltage(1.0f, 5.0f) == B::codeForVoltage(6.0f, 5.0f));
}

static void test_begin_new_board() {
  mock::reset();
  Print log;
  B board(EN, 5.0f);
  board.setErrorStream(&log);
  CHECK(board.begin());
  CHECK(Wire.begins == 1);
  CHECK(mock::pinModeOf[EN] == OUTPUT);
  CHECK(mock::pinLevel[EN] == LOW);
  CHECK(board.fault() == LM5176_OK);
  CHECK(board.setpoint() < 6.0f);  /* shipped at the lowest output */
  /* A new board has no setpoint: enable() is refused */
  CHECK(!board.enable());
  CHECK(board.lastError() == LM5176_CONFIG);
  CHECK(mock::pinLevel[EN] == LOW);
  CHECK(printed(log, "no output voltage"));
}

static void test_set_enable_disable() {
  mock::reset();
  B board(EN, 5.0f);
  CHECK(board.begin());
  CHECK(board.enable(12.0f));
  CHECK(mock::pinLevel[EN] == HIGH);
  CHECK(board.outputOn() && board.enabled());
  CHECK(Wire.dac.code == 1834);
  NEAR(board.setpoint(), 12.0, 0.006);
  /* First change is stored straight away */
  CHECK(Wire.dac.eepromCode == 1834);
  CHECK(!board.eepromPending());
  board.disable();
  CHECK(mock::pinLevel[EN] == LOW);
  CHECK(!board.enabled());
}

static void test_range_and_config() {
  mock::reset();
  Print log;
  B board(EN, 5.0f);
  board.setErrorStream(&log);
  board.begin();
  int writes = Wire.dac.writes;
  CHECK(!board.setVoltage(31.0f));
  CHECK(board.lastError() == LM5176_CONFIG);
  CHECK(Wire.dac.writes == writes);
  CHECK(!board.setVoltage(NAN));
  CHECK(printed(log, "6.0 to 30.0 V"));
  /* No EN pin */
  mock::reset();
  B noPin(-1, 5.0f);
  CHECK(noPin.begin());
  CHECK(noPin.setVoltage(12.0f));
  CHECK(!noPin.enable());
  CHECK(noPin.lastError() == LM5176_CONFIG);
  CHECK(!noPin.outputOn());
}

static void test_vlogic_guard() {
  mock::reset();
  Print log;
  B low(EN, 2.5f);
  low.setErrorStream(&log);
  CHECK(!low.begin());
  CHECK(low.lastError() == LM5176_CONFIG);
  CHECK(printed(log, "vlogic"));
  B high(EN, 6.0f);
  CHECK(!high.begin());
  B ok3(EN, 3.3f);
  CHECK(ok3.begin());
  B ok5(EN, 5.0f);
  CHECK(ok5.begin());
}

static void test_eeprom_interval() {
  mock::reset();
  B board(EN, 5.0f);
  board.begin();
  board.setVoltage(12.0f);
  CHECK(Wire.dac.eepromWrites == 1);
  mock::now += 100;
  board.setVoltage(18.0f);
  CHECK(Wire.dac.eepromWrites == 1);  /* within 10 minutes: not written yet */
  CHECK(board.eepromPending());
  mock::now += 60000;
  board.poll();
  CHECK(Wire.dac.eepromWrites == 1);
  mock::now += B::EEPROM_INTERVAL_MS;
  CHECK(board.poll() == LM5176_OK);
  CHECK(Wire.dac.eepromWrites == 2);
  CHECK(!board.eepromPending());
  NEAR(board.savedSetpoint(), 18.0, 0.006);
  /* SAVE_NOW ignores the interval, SAVE_LATER defers */
  board.setVoltage(20.0f, LM5176_SAVE_NOW);
  CHECK(Wire.dac.eepromWrites == 3);
  mock::now += B::EEPROM_INTERVAL_MS;
  board.setVoltage(21.0f, LM5176_SAVE_LATER);
  CHECK(Wire.dac.eepromWrites == 3);
  CHECK(board.save());
  CHECK(Wire.dac.eepromWrites == 4);
  CHECK(!board.save());  /* nothing to write */
  /* millis() wrap-around */
  mock::now = 0xFFFFFF00UL;
  board.setVoltage(22.0f, LM5176_SAVE_NOW);
  mock::now += 0x200;  /* wrapped, only 512 ms later */
  board.setVoltage(23.0f);
  CHECK(Wire.dac.eepromWrites == 5);
}

static void test_dac_lost_and_recovered() {
  mock::reset();
  Print log;
  B board(EN, 5.0f);
  board.setErrorStream(&log);
  board.begin();
  board.enable(24.0f);
  Wire.dac.present = false;
  CHECK(board.poll() == LM5176_DAC_NOT_FOUND);
  CHECK(mock::pinLevel[EN] == LOW);
  CHECK(board.enabled() && !board.outputOn());
  size_t n = log.lines.size();
  CHECK(printed(log, "not answering"));
  CHECK(board.poll() == LM5176_DAC_NOT_FOUND);
  CHECK(log.lines.size() == n);  /* reported once */
  /* VLOGIC restored: the DAC comes back at its EEPROM value (power-on) */
  Wire.dac.present = true;
  Wire.dac.code = Wire.dac.eepromCode;
  CHECK(board.poll() == LM5176_OK);
  CHECK(mock::pinLevel[EN] == HIGH);
  CHECK(Wire.dac.code == 654);
  /* A second loss is reported again */
  Wire.dac.present = false;
  board.poll();
  CHECK(log.lines.size() == n + 1);
}

static void test_single_bad_read_is_retried() {
  mock::reset();
  B board(EN, 5.0f);
  board.begin();
  board.enable(12.0f);
  Wire.dac.failReads = 1;
  CHECK(board.poll() == LM5176_OK);
  CHECK(mock::pinLevel[EN] == HIGH);
}

static void test_reset_call_restores_setpoint() {
  mock::reset();
  B board(EN, 5.0f);
  board.begin();
  board.enable(15.0f);
  mock::now += 1000;
  board.setVoltage(16.0f);           /* EEPROM still holds 15 V */
  Wire.dac.code = Wire.dac.eepromCode;  /* a reset call reloads the EEPROM value */
  CHECK(board.poll() == LM5176_OK);
  CHECK(Wire.dac.code == B::codeForVoltage(16.0f, 5.0f));
  CHECK(mock::pinLevel[EN] == HIGH);
}

static void test_dac_state_fault() {
  mock::reset();
  B board(EN, 5.0f);
  board.begin();
  board.enable(12.0f);
  Wire.dac.ignoreDacWrites = true;
  CHECK(!board.setVoltage(13.0f));
  CHECK(board.fault() == LM5176_DAC_STATE);
  CHECK(mock::pinLevel[EN] == LOW);
  Wire.dac.ignoreDacWrites = false;
  CHECK(board.poll() == LM5176_OK);
  CHECK(mock::pinLevel[EN] == HIGH);
}

static void test_eeprom_failure_keeps_running() {
  mock::reset();
  Print log;
  B board(EN, 5.0f);
  board.setErrorStream(&log);
  board.begin();
  Wire.dac.eepromBroken = true;
  CHECK(board.enable(12.0f));  /* the output channel still comes on */
  CHECK(mock::pinLevel[EN] == HIGH);
  CHECK(board.fault() == LM5176_EEPROM_WRITE);
  CHECK(printed(log, "could not be stored"));
  size_t n = log.lines.size();
  mock::now += 1000;
  CHECK(board.poll() == LM5176_EEPROM_WRITE);
  CHECK(log.lines.size() == n);
  Wire.dac.eepromBroken = false;
  mock::now += B::EEPROM_INTERVAL_MS;
  CHECK(board.poll() == LM5176_OK);
  CHECK(!board.eepromPending());
  CHECK(mock::pinLevel[EN] == HIGH);
}

static void test_power_down_repaired() {
  mock::reset();
  Wire.dac.pd = 1;
  Wire.dac.eepromPd = 1;
  Wire.dac.eepromCode = 1834;
  B board(EN, 5.0f);
  CHECK(board.begin());
  CHECK(board.repaired());
  CHECK(Wire.dac.pd == 0 && Wire.dac.eepromPd == 0);
  CHECK(Wire.dac.code == 1834);
  CHECK(board.enable());
}

static void test_dac_missing_at_begin_then_found() {
  mock::reset();
  Wire.dac.present = false;
  Wire.dac.code = Wire.dac.eepromCode = 1834;
  B board(EN, 5.0f);
  CHECK(!board.begin());
  CHECK(board.lastError() == LM5176_DAC_NOT_FOUND);
  CHECK(!board.enable());
  CHECK(mock::pinLevel[EN] == LOW);
  Wire.dac.present = true;
  CHECK(board.poll() == LM5176_OK);
  /* The stored setpoint is kept, not overwritten */
  CHECK(Wire.dac.eepromCode == 1834 && Wire.dac.eepromWrites == 0);
  NEAR(board.setpoint(), 12.0, 0.01);
  CHECK(board.enable());
}

static void test_without_begin() {
  mock::reset();
  B board(EN, 5.0f);
  CHECK(board.enable(12.0f));  /* begin() is called on first use */
  CHECK(mock::pinModeOf[EN] == OUTPUT);
  CHECK(mock::pinLevel[EN] == HIGH);
}

static void test_begin_without_wire() {
  mock::reset();
  B board(EN, 5.0f);
  CHECK(board.begin(false));
  CHECK(Wire.begins == 0);
}

static void test_two_boards_on_one_bus() {
  mock::reset();
  Wire.dac2.present = true;
  B one(7, 5.0f);
  B two(8, 5.0f, Wire, B::ADDRESS_ALT);
  CHECK(one.begin() && two.begin());
  CHECK(one.enable(24.0f));
  CHECK(two.enable(12.0f));
  CHECK(Wire.dac.code == B::codeForVoltage(24.0f, 5.0f));
  CHECK(Wire.dac2.code == B::codeForVoltage(12.0f, 5.0f));
  CHECK(mock::pinLevel[7] == HIGH && mock::pinLevel[8] == HIGH);
  two.disable();
  CHECK(mock::pinLevel[7] == HIGH && mock::pinLevel[8] == LOW);
  CHECK(one.poll() == LM5176_OK && two.poll() == LM5176_OK);
}

static void test_jumper_mismatch_message() {
  /* Jumper open (DAC at 0x60) but the program asks for 0x61 */
  mock::reset();
  Print log;
  B board(EN, 5.0f, Wire, B::ADDRESS_ALT);
  board.setErrorStream(&log);
  CHECK(!board.begin());
  CHECK(board.lastError() == LM5176_DAC_NOT_FOUND);
  CHECK(printed(log, "ADDR"));
  CHECK(!board.enable(12.0f));
  CHECK(mock::pinLevel[EN] == LOW);
  /* Jumper bridged (DAC at 0x61) but the program uses 0x60 */
  mock::reset();
  Wire.dac.present = false;
  Wire.dac2.present = true;
  Print log2;
  B b2(EN, 5.0f);
  b2.setErrorStream(&log2);
  CHECK(!b2.begin());
  CHECK(printed(log2, "ADDR"));
  /* No DAC anywhere: the wiring message */
  mock::reset();
  Wire.dac.present = false;
  Print log3;
  B b3(EN, 5.0f);
  b3.setErrorStream(&log3);
  CHECK(!b3.begin());
  CHECK(printed(log3, "not answering") && !printed(log3, "ADDR"));
}

static void test_display_follows_output() {
  mock::reset();
  Wire.disp.fitted = true;
  Wire.disp.rstPin = EN;
  B board(EN, 5.0f);
  CHECK(board.begin());
  CHECK(Wire.disp.text() == "  ");
  CHECK(!board.displayOk());
  CHECK(board.enable(12.0f));
  CHECK(Wire.disp.text() == "12");
  CHECK(board.displayOk());
  CHECK(Wire.disp.maxStep() == 41);           /* 1.5 mA */
  CHECK(board.setVoltage(23.7f));
  CHECK(Wire.disp.text() == "24");
  board.disable();
  CHECK(Wire.disp.text() == "  ");            /* held in reset by the enable pin */
  CHECK(board.setVoltage(8.0f));
  CHECK(Wire.disp.text() == "  ");
  CHECK(board.enable());
  CHECK(Wire.disp.text() == " 8");
  CHECK(board.setDisplayBrightness(4.0f));
  CHECK(Wire.disp.maxStep() == 110);
  CHECK(!board.setDisplayBrightness(9.0f));
  CHECK(board.lastError() == LM5176_CONFIG);
}

static void test_display_fault_and_retry() {
  mock::reset();
  Wire.disp.fitted = true;
  Wire.disp.rstPin = EN;
  B board(EN, 5.0f);
  CHECK(board.begin());
  CHECK(board.enable(15.0f));
  Wire.dac.present = false;                   /* DAC lost: output channel and display off */
  board.poll();
  CHECK(Wire.disp.text() == "  ");
  Wire.dac.present = true;
  board.poll();
  CHECK(mock::pinLevel[EN] == HIGH);
  CHECK(Wire.disp.text() == "15");
  Wire.disp.fitted = false;                   /* display stops answering: output channel unaffected */
  CHECK(board.setVoltage(13.0f));
  CHECK(!board.displayOk());
  CHECK(mock::pinLevel[EN] == HIGH);
  Wire.disp.fitted = true;
  board.poll();
  CHECK(board.displayOk());
  CHECK(Wire.disp.text() == "13");
}

static void test_display_fault_codes() {
  mock::reset();
  Wire.disp.fitted = true;
  Wire.disp.rstPin = EN;
  B board(EN, 5.0f);
  CHECK(board.begin());
  CHECK(board.faultCode() == nullptr);
  Wire.dac.eepromBroken = true;
  CHECK(board.enable(12.0f));               /* non-fatal A1: output channel on, code shown first */
  CHECK(std::string(board.faultCode()) == "A1");
  CHECK(Wire.disp.text() == "A1");
  const char *expect[4] = {"12", "A1", "12", "A1"};
  for (int i = 0; i < 4; i++) {
    mock::now += 1000;
    board.poll();
    CHECK(Wire.disp.text() == expect[i]);
  }
  Wire.dac.eepromBroken = false;
  mock::now += B::EEPROM_INTERVAL_MS;
  CHECK(board.poll() == LM5176_OK);
  CHECK(Wire.disp.text() == "12");
  mock::now += 1000;
  board.poll();
  CHECK(Wire.disp.text() == "12");          /* no more alternation */
  Wire.dac.present = false;                 /* fatal E1: output channel off, display dark */
  board.poll();
  CHECK(std::string(board.faultCode()) == "E1");
  CHECK(Wire.disp.text() == "  ");
  CHECK(std::string(B::faultCodeOf(LM5176_DAC_STATE)) == "E2");
}

static void test_board_without_display() {
  mock::reset();
  B board(EN, 5.0f);
  CHECK(board.begin());
  CHECK(board.enable(12.0f));
  CHECK(!board.displayOk());
  CHECK(board.poll() == LM5176_OK);
  CHECK(board.setVoltage(14.0f));
}

/* A board 1.2 % high with 60 mV of bow, as in the Python tests. */
static float bowed(float v) {
  float x = (v - 18.0f) / 12.0f;
  return 1.012f * v - 0.15f + 0.06f * (1.0f - x * x);
}

static float actual(float (*err)(float), float vlogic) { return err(B::voltageForCode(Wire.dac.code, vlogic)); }

static void test_calibration() {
  mock::reset();
  B board(EN, 3.3f);
  CHECK(board.begin());
  CHECK(!board.calibrated());
  const float pts[3] = {7.0f, 20.0f, 29.0f};
  float rd[3];
  for (int i = 0; i < 3; i++) {
    CHECK(board.enable(pts[i]));
    rd[i] = actual(bowed, 3.3f);
  }
  CHECK(board.setCalibration(pts, rd, 3));
  CHECK(board.calibrated());
  NEAR(actual(bowed, 3.3f), 29.0f, 0.01);   /* present setting re-applied with the calibration */
  float worst = 0;
  for (float v = 6.0f; v <= 30.0f; v += 0.5f) {
    CHECK(board.setVoltage(v));
    float e = fabs(actual(bowed, 3.3f) - v);
    if (e > worst) worst = e;
    NEAR(board.setpoint(), actual(bowed, 3.3f), 0.003);
  }
  CHECK(worst < 0.01f);
  /* rejected readings keep the old calibration */
  const float bad[2] = {8.0f, 28.0f}, badr[2] = {18.0f, 28.0f};
  CHECK(!board.setCalibration(bad, badr, 2));
  CHECK(board.lastError() == LM5176_CONFIG);
  CHECK(board.calibrated());
  const float close[3] = {8.0f, 10.0f, 28.0f}, closer[3] = {8.0f, 10.0f, 28.0f};
  CHECK(!board.setCalibration(close, closer, 3));
  CHECK(!board.setCalibration(pts, rd, 1));
  CHECK(!board.setCalibration(pts, rd, 7));
  /* clearing leaves the output where it is */
  float before = actual(bowed, 3.3f);
  board.clearCalibration();
  CHECK(!board.calibrated());
  NEAR(actual(bowed, 3.3f), before, 1e-6);
}

static float low(float v) { return 0.985f * v - 0.25f; }  /* tops out at 29.94 V */

static void test_calibration_limit_a2() {
  mock::reset();
  Wire.disp.fitted = true;
  Wire.disp.rstPin = EN;
  B board(EN, 3.3f);
  Print out;
  board.setErrorStream(&out);
  CHECK(board.begin());
  const float pts[2] = {9.0f, 28.0f};
  float rd[2];
  for (int i = 0; i < 2; i++) {
    CHECK(board.enable(pts[i]));
    rd[i] = actual(low, 3.3f);
  }
  CHECK(board.setCalibration(pts, rd, 2));
  CHECK(board.maxVoltage() < 30.0f);
  CHECK(board.setVoltage(30.0f));            /* runs at its highest voltage */
  CHECK(Wire.dac.code == 0);
  CHECK(board.fault() == LM5176_SETPOINT_LIMITED);
  CHECK(std::string(board.faultCode()) == "A2");
  CHECK(board.outputOn());
  CHECK(printed(out, "LM5176 A2"));
  size_t lines = out.lines.size();
  CHECK(board.setVoltage(30.0f));
  CHECK(out.lines.size() == lines);          /* reported once */
  CHECK(Wire.disp.text() == "A2");
  const char *expect[4] = {"30", "A2", "30", "A2"};
  for (int i = 0; i < 4; i++) {
    mock::now += 1000;
    CHECK(board.poll() == LM5176_SETPOINT_LIMITED);
    CHECK(Wire.disp.text() == expect[i]);
  }
  CHECK(board.setVoltage(24.0f));
  CHECK(board.fault() == LM5176_OK);
  CHECK(Wire.disp.text() == "24");
}

static float high(float v) { return 1.012f * v + 0.2f; }

static void test_calibration_high_board_reaches_6v() {
  mock::reset();
  B board(EN, 3.3f);
  CHECK(board.begin());
  const float pts[4] = {6.0f, 14.0f, 24.0f, 30.0f};
  float rd[4];
  for (int i = 0; i < 4; i++) {
    CHECK(board.enable(pts[i]));
    rd[i] = actual(high, 3.3f);
  }
  CHECK(board.setCalibration(pts, rd, 4));
  CHECK(board.setVoltage(6.0f));
  CHECK(B::voltageForCode(Wire.dac.code, 3.3f) < 6.0f);
  NEAR(actual(high, 3.3f), 6.0f, 0.01);
  board.disable();
  CHECK(board.enable());
  CHECK(board.outputOn());
}

static float nominalOf(float v) { return B::voltageForCode(B::codeForVoltage(v, 3.3f), 3.3f); }

static void test_calibration_screening() {
  mock::reset();
  B board(EN, 3.3f);
  CHECK(board.begin());
  float a, lo, hi;
  board.expectedRange(6.0f, &a, &lo, &hi);   /* the accuracy table: 6.02, 5.25-6.79 V */
  NEAR(a, 6.021, 0.005);
  NEAR(lo, 5.250, 0.005);
  NEAR(hi, 6.791, 0.005);
  const float s4[4] = {8.0f, 29.0f, 20.0f, 13.0f};
  float r4[4];
  for (int i = 0; i < 4; i++) r4[i] = bowed(nominalOf(s4[i]));
  CHECK(board.screenCalibration(s4, r4, 2) == 0);
  CHECK(board.screenCalibration(s4, r4, 3) == 0);
  CHECK(board.screenCalibration(s4, r4, 4) == 0);
  /* (a) outside 120 % of the expected range */
  board.expectedRange(nominalOf(29.0f), &a, &lo, &hi);
  float r2[2] = {r4[0], a + 1.19f * (hi - a)};
  CHECK(board.screenCalibration(s4, r2, 2) == 0);
  r2[1] = a + 1.21f * (hi - a);
  CHECK(board.screenCalibration(s4, r2, 2) == 0x02);
  CHECK(board.screenCalibration(s4, r2, 2, 0x02) == 0);     /* confirmed */
  /* (b) leave one out: a clear outlier among four is identified, wherever it is */
  for (int i = 0; i < 4; i++) {
    float t[4] = {r4[0], r4[1], r4[2], r4[3]};
    t[i] += 0.5f;
    CHECK(board.screenCalibration(s4, t, 4) == (1 << i));
  }
  /* among three, the readings over the limit are flagged */
  float t3[3] = {r4[0], r4[1], r4[2] + 0.5f};
  CHECK((board.screenCalibration(s4, t3, 3) & 0x04) != 0);
  /* a small difference is not flagged */
  float s5[4] = {r4[0], r4[1], r4[2], r4[3] + 0.05f};
  CHECK(board.screenCalibration(s4, s5, 4) == 0);
  /* setCalibration leaves a clear outlier out */
  float o4[4] = {r4[0], r4[1], r4[2], r4[3] + 0.5f};
  CHECK(board.setCalibration(s4, o4, 4));
  CHECK(board.calibrationFlags() == 0x08);
  CHECK(board.calibrated());
  /* and rejects when too few readings would be left */
  float bad2[2] = {r4[0], 31.0f};
  CHECK(!board.setCalibration(s4, bad2, 2));
  CHECK(board.lastError() == LM5176_CONFIG);
  /* the order of the arrays does not matter */
  const float sr[4] = {13.0f, 8.0f, 29.0f, 20.0f};
  float tr[4] = {r4[3], r4[0], r4[1], r4[2] + 0.5f};
  CHECK(board.screenCalibration(sr, tr, 4) == 0x08);
}

static void test_calibration_fit() {
  mock::reset();
  B board(EN, 3.3f);
  CHECK(board.begin());
  /* least squares with more readings than the curve needs: exact for a quadratic board */
  const float s6[6] = {8.0f, 29.0f, 20.0f, 13.0f, 24.0f, 17.0f};
  float r6[6];
  for (int i = 0; i < 6; i++) r6[i] = bowed(nominalOf(s6[i]));
  CHECK(board.setCalibration(s6, r6, 6));
  for (float v = 6.0f; v <= 30.0f; v += 1.0f) {
    CHECK(board.setVoltage(v));
    NEAR(bowed(B::voltageForCode(Wire.dac.code, 3.3f)), v, 0.005);
  }
  CHECK(!board.setCalibration(s6, r6, 7));
}

int main() {
  test_two_boards_on_one_bus();
  test_jumper_mismatch_message();
  test_conversions();
  test_begin_new_board();
  test_set_enable_disable();
  test_range_and_config();
  test_vlogic_guard();
  test_eeprom_interval();
  test_dac_lost_and_recovered();
  test_single_bad_read_is_retried();
  test_reset_call_restores_setpoint();
  test_dac_state_fault();
  test_eeprom_failure_keeps_running();
  test_power_down_repaired();
  test_dac_missing_at_begin_then_found();
  test_without_begin();
  test_begin_without_wire();
  test_display_follows_output();
  test_display_fault_and_retry();
  test_board_without_display();
  test_display_fault_codes();
  test_calibration();
  test_calibration_limit_a2();
  test_calibration_high_board_reaches_6v();
  test_calibration_screening();
  test_calibration_fit();
  printf("%d checks, %d failures\n", checks, failures);
  return failures ? 1 : 0;
}
