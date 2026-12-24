#include "charger.h"
#include "config.h"
#include "hal.h"

enum { ADDR = 0x6B };
enum { VSYSMIN = 0x00, VREG = 0x01, ICHG = 0x03, VINDPM = 0x05, IINDPM = 0x06, PRECHG = 0x08, TERM = 0x09, RECHG = 0x0A, TIMER = 0x0E,
       CTRL0 = 0x0F, CTRL1 = 0x10, CTRL2 = 0x11, CTRL5 = 0x14, NTC0 = 0x17, NTC1 = 0x18, STAT0 = 0x1B, FAULT0 = 0x20, ADC = 0x2E, ADC_OFF1 = 0x30,
       IBUS = 0x31, PART = 0x48 };

#define CTRL5_BASE   0x34   // measure discharge current (bit 5), input limit register on (bit 2), no ship transistor (bit 7)
#define CTRL5_PIN    0x02   // the ILIM pin limits too: about 0.5 A
#define CTRL0_BASE   0x02   // stop when full. Bit 7 clear: no automatic discharge of an over-voltage battery
#define CTRL0_CHARGE 0x20
#define CTRL0_HIZ    0x04   // input off
#define CTRL1_VALUE  0x85   // 26 V input limit, watchdog 40 s. Bit 3 feeds the watchdog

// what every setting must read back as. The chip forgets most of them when its watchdog runs out
typedef struct { uint8_t reg, len; uint16_t val; } set_t;
static set_t set[] = {
    { RECHG,  1, 0xE7 },                  // 4 cells, start again 0.4 V below full. Before VREG: writing the cell count resets VREG
    { VREG,   2, CHG_NORMAL_MV / 10 },
    { ICHG,   2, CHG_MA / 10 },
    { PRECHG, 1, 0xC6 },                  // 240 mA below 71 % of full
    { TERM,   1, 0x05 },                  // full at 200 mA
    { TIMER,  1, 0x3F },                  // 24 h, slower when the source is weak: 500 mA at 5 V needs that long
    { CTRL0,  1, CTRL0_BASE },
    { CTRL2,  1, 0x00 },                  // no D+/D- detection: those pins are not connected, and it would set 3 A by itself
    { NTC0,   1, 0x1A },                  // no charging above 45 C, 20 % current below 10 C
    { NTC1,   1, 0x54 },                  // the chip's own temperature steps, thermistor not ignored
    { CTRL5,  1, CTRL5_BASE | CTRL5_PIN },
    { IINDPM, 2, SRC_DEFAULT_MA / 10 },
    { ADC,    1, 0x80 },                  // measure all the time, best resolution
    { ADC_OFF1, 1, 0xF0 },                // but not the unused pins
};
enum { N_SET = sizeof set / sizeof set[0] };

static uint16_t *want(uint8_t reg) {
    for (int i = 0; i < N_SET; i++) if (set[i].reg == reg) return &set[i].val;
    return 0;
}
static bool put(uint8_t reg, uint8_t len, uint16_t v) {
    uint8_t d[2] = { (uint8_t)(v >> 8), (uint8_t)v };
    return i2c_write(BUS_MAIN, ADDR, reg, len == 2 ? d : d + 1, len);
}
static bool get(uint8_t reg, uint8_t len, uint16_t *v) {
    uint8_t d[2] = { 0, 0 };
    if (!i2c_read(BUS_MAIN, ADDR, reg, len == 2 ? d : d + 1, len)) return false;
    *v = (uint16_t)(d[0] << 8 | d[1]);
    return true;
}
// The pin's limit (0.43 to 0.57 A) also holds the input current register down, and the chip sets EN_HIZ by itself on a poor source
static bool same(uint8_t reg, uint16_t is, uint16_t wants) {
    return reg == IINDPM ? is <= wants : reg == CTRL0 ? (is & ~CTRL0_HIZ) == wants : is == wants;
}
static bool change(uint8_t reg, uint8_t len, uint16_t v) {   // write, read back, remember
    uint16_t r = 0;
    *want(reg) = v;
    return put(reg, len, v) && get(reg, len, &r) && same(reg, r, v);
}
static bool settings_hold(void) {
    uint16_t r = 0;
    for (int i = 0; i < N_SET; i++)
        if (!get(set[i].reg, set[i].len, &r) || !same(set[i].reg, r, set[i].val)) { say("charger: reg %02x reads %x, wants %x", set[i].reg, r, set[i].val); return false; }
    return true;
}

static bool limit_by_pin(void) {
    // the pin first: from here on nothing can draw more than 0.5 A, whatever the register says
    bool ok = change(CTRL5, 1, CTRL5_BASE | CTRL5_PIN);
    put(VINDPM, 1, 44);                             // 4.4 V. The one for a 20 V source would block a 5 V source
    return change(IINDPM, 2, SRC_DEFAULT_MA / 10) && ok;
}

static bool write_all(void) {
    for (int i = 0; i < N_SET; i++) if (!put(set[i].reg, set[i].len, set[i].val)) return false;
    return true;
}

bool charger_init(bool allow_charge) {
    uint16_t part = 0, cells = 0;
    *want(CTRL5) = CTRL5_BASE | CTRL5_PIN;
    *want(IINDPM) = SRC_DEFAULT_MA / 10;
    *want(CTRL0) = CTRL0_BASE;                      // charging stays off until everything has been read back
    if (!get(PART, 1, &part) || (part & 0x38) != 0x18) { pin_set(CHG_CE_N, true); say("charger: no answer, or not a BQ25798 (%02x)", part); return false; }
    // the PROG resistor must have said 4 cells. Anything else means a wrong or broken part: do not charge
    if (!get(RECHG, 1, &cells) || (cells >> 6) != 3) { pin_set(CHG_CE_N, true); say("charger: set for %d cells, not 4", (cells >> 6) + 1); return false; }
    if (!put(CTRL1, 1, CTRL1_VALUE | 0x08) || !limit_by_pin() || !write_all() || !settings_hold()) { pin_set(CHG_CE_N, true); return false; }
    return charger_allow(allow_charge);
}

bool charger_allow(bool charge) {
    pin_set(CHG_CE_N, !charge);
    return change(CTRL0, 1, CTRL0_BASE | (charge ? CTRL0_CHARGE : 0));
}

bool charger_full(bool full) { return change(VREG, 2, (full ? CHG_FULL_MV : CHG_NORMAL_MV) / 10); }

bool charger_input(uint16_t mv, uint16_t ma) {
    if (!mv || ma <= SRC_DEFAULT_MA) return limit_by_pin();
    if (ma > 3000) ma = 3000;
    uint16_t lim = (uint16_t)(ma * SRC_MARGIN_PCT / 1000), floor = (uint16_t)(mv * 9u / 1000u), r = 0;
    if (floor < 44) floor = 44;                     // 4.4 V: a 5 V source with a thin cable still charges
    // the pin's limit must go before the register takes a higher value. Until then the register still says 0.5 A.
    // Back off when the source sags below 90 %. The register only holds a value while a source is there
    if (!put(VINDPM, 1, floor) || !get(VINDPM, 1, &r) || r != floor || !change(IINDPM, 2, SRC_DEFAULT_MA / 10) ||
        !change(CTRL5, 1, CTRL5_BASE) || !change(IINDPM, 2, lim) || !get(IINDPM, 2, &r) || r != lim) {
        limit_by_pin();
        return false;
    }
    return true;
}

bool charger_poll(charger_t *c) {
    uint8_t s[7], a[18];
    *c = (charger_t){ 0 };
    if (!put(CTRL1, 1, CTRL1_VALUE | 0x08)) return false;
    if (!i2c_read(BUS_MAIN, ADDR, STAT0, s, 5) || !i2c_read(BUS_MAIN, ADDR, FAULT0, s + 5, 2) || !i2c_read(BUS_MAIN, ADDR, IBUS, a, 18)) return false;
    if (!settings_hold()) return false;             // the caller starts again with charger_init
    // input switched off by the chip: a poor source or a short. It tries a poor source again every 7 minutes, we do once a minute
    static int off;
    uint16_t c0 = 0;
    bool hiz = get(CTRL0, 1, &c0) && c0 & CTRL0_HIZ;
    if (!hiz) off = 0;
    else if (++off >= 60) { off = 0; say("charger: input was off, trying again"); put(CTRL0, 1, *want(CTRL0)); }
    #define W(i) ((uint16_t)(a[i] << 8 | a[(i) + 1]))
    c->answers = true;
    for (int i = 0; i < 5; i++) c->stat[i] = s[i];
    c->bad[0] = s[5]; c->bad[1] = s[6];
    c->ibus_ma = (int16_t)W(0); c->ibat_ma = (int16_t)W(2); c->vbus_mv = W(4); c->vbat_mv = W(10); c->vsys_mv = W(12);
    c->ts_pct10 = (uint16_t)(W(14) * 1000u / 1024u);
    c->die_c = (int8_t)((int16_t)W(16) / 2);
    c->vbus = s[0] & 0x01; c->power_good = s[0] & 0x08;
    uint8_t phase = s[1] >> 5;
    c->charging = phase >= 1 && phase <= 6; c->done = phase == 7;
    // the thermistor divider only has its supply while a source is plugged in
    c->battery_off = c->power_good && c->ts_pct10 > BATT_OFF_TS_PCT * 10;
    c->too_hot = c->power_good && (s[4] & 0x01);
    // supply and battery over-voltage, over-current, SYS short, over-temperature, or a charge timer that ran out
    c->fault = hiz || (s[5] & 0x7C) || (s[6] & 0xC4) || (s[3] & 0x0E);
    return true;
}

void charger_sleep(void) {
    limit_by_pin();
    change(ADC, 1, 0x00);
    change(CTRL5, 1, (CTRL5_BASE | CTRL5_PIN) & ~0x20);   // the discharge current sense costs battery
    put(CTRL1, 1, CTRL1_VALUE & ~0x07);                   // nobody will feed the watchdog. The settings stay, with the 0.5 A limit
    *want(ADC) = 0x80;
}
