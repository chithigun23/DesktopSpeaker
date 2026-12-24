#include "amp.h"
#include "config.h"
#include "hal.h"

enum { CTRL1 = 0x02, CTRL2 = 0x03, SAP1 = 0x33, FS_MON = 0x37, CLKDET = 0x39, DVOL = 0x4C, AGAIN = 0x54, GPIO_OE = 0x60, GPIO0_SEL = 0x61, DIE = 0x67, STATE = 0x68,
       FAULTS = 0x70, CLEAR = 0x78 };
enum { DEEP_SLEEP = 0x10, HIZ = 0x02, PLAY = 0x03 };
static const uint8_t addr[2] = { 0x4C, 0x4D };
static const uint8_t mode[2] = { 0x00, 0x04 };      // 384 kHz, BD modulation. Bit 2: both halves in parallel

static bool put(int w, uint8_t reg, uint8_t v) { return i2c_write(BUS_MAIN, addr[w], reg, &v, 1); }
static int  get(int w, uint8_t reg) { uint8_t v; return i2c_read(BUS_MAIN, addr[w], reg, &v, 1) ? v : -1; }
static bool sure(int w, uint8_t reg, uint8_t v) { return put(w, reg, v) && get(w, reg) == v; }
static bool fail(int w, const char *why, int v) { say("amp %d: %s (%d)", w, why, v); amp_off(w); return false; }

bool amp_on(int w) {
    // page 0 of book 0, then make sure the outputs are off before anything else
    if (!put(w, 0x00, 0) || !put(w, 0x7F, 0) || !put(w, 0x00, 0)) return fail(w, "no answer", 0);
    int id = get(w, DIE);
    if (id != 0x95) return fail(w, "wrong chip", id);
    if (!sure(w, CTRL2, DEEP_SLEEP)) return fail(w, "not in deep sleep", get(w, CTRL2));
    // THE RULE: the woofer chip starts in stereo mode, which shorts its two halves together. It must read back as parallel
    // before it leaves deep sleep
    if (!sure(w, CTRL1, mode[w])) return fail(w, "output mode did not hold", get(w, CTRL1));
    if (!sure(w, AGAIN, AMP_AGAIN_STEPS) || !sure(w, SAP1, 0x03) || !sure(w, GPIO0_SEL, 0x0B) || !sure(w, GPIO_OE, 0x01) || !sure(w, DVOL, 0x30))
        return fail(w, "settings did not hold", 0);
    if (get(w, CTRL1) != mode[w]) return fail(w, "output mode changed", get(w, CTRL1));
    if (!put(w, CTRL2, HIZ)) return fail(w, "no answer", 1);
    wait_ms(10);                                    // its DSP starts
    int fs = 0;
    for (int i = 0; i < 20 && (fs = get(w, FS_MON) & 0x0F) != 9; i++) wait_ms(5);
    int clk = get(w, CLKDET) & 0x3F;
    if (fs != 9) return fail(w, "clocks not seen", fs << 8 | clk);
    if (clk) say("amp %d: clock status %02x", w, clk);        // the data sheet does not say which bits mean good
    put(w, CLEAR, 0x80);
    if (get(w, CTRL1) != mode[w]) return fail(w, "output mode changed", get(w, CTRL1));
    if (!put(w, CTRL2, PLAY)) return fail(w, "no answer", 2);
    wait_ms(10);
    int st = get(w, STATE);
    if (st != 3) return fail(w, "does not play", st);
    return true;
}

void amp_off(int w) {
    if (get(w, CTRL2) == PLAY && get(w, CTRL1) == mode[w]) {
        put(w, CTRL2, HIZ);
        wait_ms(8);                                 // it ramps down first: 6 ms or more
    }
    put(w, CTRL2, DEEP_SLEEP);
}

amp_state_t amp_poll(int w) {
    amp_state_t s = { 0 };
    if (get(w, CTRL1) != mode[w] || get(w, CTRL2) != PLAY || !i2c_read(BUS_MAIN, addr[w], FAULTS, s.raw, 4)) { s.lost = true; return s; }
    s.tripped = (s.raw[0] & 0x0F) || (s.raw[2] & 0x01) || get(w, STATE) != 3;   // DC, over-current, over-temperature, or not playing
    s.hot = s.raw[3] & 0x0F;
    if (s.hot && !s.tripped) put(w, CLEAR, 0x80);   // the warning stays until it is cleared
    return s;
}
