// Runs the real application code against a pretend board: charger, amplifiers, USB-PD chip and pins, in fake time.
// Each rule that protects hardware is checked on every step, not only at the end of a case
#include <math.h>
#include <setjmp.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../src/app.h"
#include "../src/charger.h"
#include "../src/config.h"
#include "../src/dsp.h"
#include "../src/hal.h"
#include "../src/pd.h"

static const char *test_name = "";
static int checks;
static bool loud;
#define OK(c) do { checks++; if (!(c)) { printf("FAILED %s: %s (line %d, %u ms)\n", test_name, #c, __LINE__, (unsigned)now_ms()); exit(1); } } while (0)

// ---- the board ----
static uint32_t t_ms, keep[8];
static bool pins[PIN_COUNT];
static bool crystal = true, button_woke, debugger, usb_on, audio_on, bus_dead;
static int knob;
static jmp_buf slept;
static uint8_t chg[0x49]; static bool chg_gone; static uint32_t chg_fed;
static uint8_t amp[2][256]; static bool amp_gone[2], pbtl_stuck; static int amp_starts[2];
static struct { bool in; uint16_t mv, ma; bool pd; } usbc;           // what is plugged in
static float batt_v = 15.0f; static bool batt_in = true;
static int ibat, pin_ma = 430; static bool latched_hot[2];

static void put16(int r, int v) { chg[r] = (uint8_t)(v >> 8); chg[r + 1] = (uint8_t)v; }
static int get16(int r) { return chg[r] << 8 | chg[r + 1]; }
static void chg_reset(void) {
    memset(chg, 0, sizeof chg);
    put16(0x01, 1680); put16(0x03, 100); chg[0x05] = 0x24; put16(0x06, 300); chg[0x08] = 0xC3; chg[0x09] = 0x05; chg[0x0A] = 0xE3; chg[0x0E] = 0x3D;
    chg[0x0F] = 0xA2; chg[0x10] = 0x85; chg[0x11] = 0x40; chg[0x14] = 0x16; chg[0x17] = 0x7A; chg[0x18] = 0x54; chg[0x48] = 0x19;
}
static int input_limit_ma(void) {                                    // what the charger may draw now
    int m = 99999;
    if (chg[0x14] & 4) m = get16(0x06) * 10;
    if (chg[0x14] & 2 && m > 500) m = 500;
    return m;
}
static void rules(void) {
    // the woofer amplifier never leaves deep sleep in stereo mode
    if (pins[AMP_PDN_N] && !amp_gone[1] && (amp[1][3] & 3) != 0) OK(amp[1][2] == 0x04);
    // no amplifier runs without its clocks
    for (int i = 0; i < 2; i++) if (pins[AMP_PDN_N] && (amp[i][3] & 3) == 3) OK(audio_on);
    // nothing drives the sockets' electronics, converters or relay while their supply is off
    if (!pins[EN_5V]) OK(!pins[HP_EN] && !pins[DAC_UNMUTE] && !pins[HP_RELAY] && !audio_on);
    if (pins[HP_RELAY]) OK(pins[HP_EN] && pins[DAC_UNMUTE] && (amp[0][3] & 3) != 3);
    // the input is never loaded beyond what the source gives
    if (usbc.in) OK(input_limit_ma() <= (usbc.pd ? usbc.ma : 500));
    // charge voltage and current, once the firmware has set the chip up
    if (!pins[CHG_CE_N] && chg[0x0F] & 0x20 && chg[0x2E] & 0x80) { OK(get16(1) <= 1664); OK(get16(3) <= 250); OK(!(chg[0x0F] & 0x80)); }
}
static void chg_world(void) {
    bool vb = usbc.in, ts_open = !batt_in;
    chg[0x1B] = vb ? 0x09 : 0; chg[0x1C] = 0;
    if (vb && chg[0x0F] & 0x20 && !pins[CHG_CE_N] && !ts_open) chg[0x1C] = (batt_v * 100 >= get16(1) - 1 ? 7 : 3) << 5;
    put16(0x35, vb ? usbc.mv : 0); put16(0x31, vb ? 300 : 0); put16(0x33, vb ? (ibat > 0 ? ibat : 0) : ibat);      // battery helping a source: not reported
    int v = batt_in ? (int)(batt_v * 1000) : vb ? 16000 : 0;
    put16(0x3B, batt_in ? v : 0); put16(0x3D, v); put16(0x3F, ts_open ? 870 : 600); put16(0x41, 60);
    if (!vb) chg[0x05] = 0x24;
    if (chg[0x10] & 7 && t_ms - chg_fed > 40000) { uint8_t e = chg[0x14]; int ii = get16(6); chg_reset(); chg[0x14] = e; put16(6, ii); chg_fed = t_ms; }
}
uint32_t now_ms(void) { return t_ms; }
static int32_t in_usb[2 * BLOCK], fr[2 * BLOCK], wo[2 * BLOCK], ph[2 * BLOCK]; static bool usb_play;
static int peak_front, peak_woof, peak_ph;
static void ms_passes(void) {
    t_ms++;
    pins[PLUG_EVENT] = usbc.in;
    chg_world();
    if (audio_on) {
        app_audio_source(usb_play ? in_usb : 0, in_usb, fr, wo, ph);
        peak_front = peak_woof = peak_ph = 0;
        for (int i = 0; i < 2 * BLOCK; i++) {
            if (abs(fr[i] / 256) > peak_front) peak_front = abs(fr[i] / 256);
            if (abs(wo[i] / 256) > peak_woof) peak_woof = abs(wo[i] / 256);
            if (abs(ph[i] / 256) > peak_ph) peak_ph = abs(ph[i] / 256);
        }
    }
    rules();
}
void wait_ms(uint32_t t) { for (uint32_t i = 0; i <= t; i++) ms_passes(); }
void pin_set(pin_t p, bool h) { pins[p] = h; if (p == AMP_PDN_N && !h) { memset(amp, 0, sizeof amp); amp[0][3] = amp[1][3] = 0x10; } rules(); }
bool pin_get(pin_t p) { return pins[p]; }
bool i2c_write(bus_t b, uint8_t ad, uint8_t r, const uint8_t *d, uint8_t n) {
    if (bus_dead) return false;
    if (b == BUS_PD) return false;
    if (ad == 0x6B) {
        if (chg_gone) return false;
        for (int i = 0; i < n; i++) {
            uint8_t v = d[i];
            if (r + i == 0x10) { if (v & 8) chg_fed = t_ms; v &= ~8; }
            if (r + i == 0x0A && (v ^ chg[0x0A]) & 0xC0) put16(1, 420 * ((v >> 6) + 1));
            chg[r + i] = v;
        }
        if (chg[0x14] & 2 && get16(6) > pin_ma / 10) put16(6, pin_ma / 10);      // the pin's limit holds the register down
    } else {
        int w = ad - 0x4C;
        OK(w == 0 || w == 1);
        if (amp_gone[w] || !pins[AMP_PDN_N]) return false;
        if (w == 1 && r == 2 && pbtl_stuck) return true;
        for (int i = 0; i < n; i++) amp[w][r + i] = d[i];
        if (r == 3 && (d[0] & 3) == 3) amp_starts[w]++;
        if (r == 0x78) { memset(&amp[w][0x70], 0, 4); if (latched_hot[w]) amp[w][0x73] = 1; }
    }
    rules();
    return true;
}
bool i2c_read(bus_t b, uint8_t ad, uint8_t r, uint8_t *d, uint8_t n) {
    if (bus_dead) return false;
    if (b == BUS_PD) {
        OK(ad == 0x20);
        OK(usbc.in);                                                  // that chip has no power without a cable
        memset(d, 0, n);
        uint32_t v = !usbc.pd ? 0 : r == 0x34 ? (uint32_t)usbc.mv / 50 << 10 | usbc.ma / 10 : (uint32_t)usbc.ma / 10 << 10 | usbc.ma / 10;
        d[0] = r == 0x34 ? 6 : 4;
        for (int i = 0; i < 4; i++) d[1 + i] = (uint8_t)(v >> 8 * i);
        return true;
    }
    if (ad == 0x6B) { if (chg_gone) return false; chg_world(); memcpy(d, chg + r, n); return true; }
    int w = ad - 0x4C;
    if (amp_gone[w] || !pins[AMP_PDN_N]) return false;
    amp[w][0x67] = 0x95; amp[w][0x68] = amp[w][3] & 3; amp[w][0x37] = audio_on && !(amp[w][3] & 0x10) ? 9 : 0;
    if ((amp[w][0x70] & 15) || amp[w][0x72] & 1) amp[w][0x68] = 2;
    memcpy(d, &amp[w][r], n);
    return true;
}
bool clocks_ok(void) { return crystal; }
void audio_start(void) { audio_on = true; OK(pins[EN_5V]); }
void audio_stop(void) { audio_on = false; }
int knob_edges(void) { int k = knob; knob = 0; return k; }
void usb_attach(bool on) { usb_on = on; }
bool usb_playing(void) { return usb_play; }
bool debugger_here(void) { return debugger; }
bool woke_by_button(void) { return button_woke; }
uint32_t keep_get(int i) { return keep[i]; }
void keep_set(int i, uint32_t v) { keep[i] = v; }
void deep_sleep(void) {
    OK(!pins[EN_5V] && !audio_on && !pins[AMP_PDN_N] && !pins[HP_RELAY]);
    OK(chg_gone || bus_dead || ((chg[0x10] & 7) == 0 && input_limit_ma() <= 500 && chg[0x2E] == 0 && !(chg[0x14] & 0x20)));
    longjmp(slept, 1);
}
void say(const char *f, ...) { if (!loud) return; va_list v; printf("   %7u ", (unsigned)t_ms); va_start(v, f); vprintf(f, v); va_end(v); putchar('\n'); }

// ---- helpers ----
static void fresh(const char *n) {                                    // new battery, nothing plugged in
    test_name = n; printf("- %s\n", n);
    memset(keep, 0, sizeof keep); memset(pins, 0, sizeof pins); memset(amp, 0, sizeof amp); memset(in_usb, 0, sizeof in_usb);
    amp[0][3] = amp[1][3] = 0x10; amp_starts[0] = amp_starts[1] = 0;
    crystal = true; button_woke = debugger = usb_on = audio_on = bus_dead = chg_gone = amp_gone[0] = amp_gone[1] = pbtl_stuck = usb_play = false;
    usbc.in = false; pin_ma = 430; latched_hot[0] = latched_hot[1] = false; batt_v = 15; batt_in = true; ibat = 0; knob = 0;
    pins[BTN_POWER_N] = pins[BTN_ENC_N] = pins[AMP_FAULT_N] = pins[LED_R_N] = pins[LED_G_N] = pins[LED_B_N] = true;
    chg_reset(); chg_fed = t_ms;
}
static void run(uint32_t n) { for (uint32_t e = t_ms + n; (int32_t)(e - t_ms) > 0;) { ms_passes(); app_tick(); } }
static void click(pin_t p) { run(100); pins[p] = false; run(100); pins[p] = true; run(100); }
static bool sleeps(uint32_t n) { if (setjmp(slept)) return true; run(n); return false; }
static void plug(uint16_t mv, uint16_t ma, bool pd) { usbc.in = true; usbc.mv = mv; usbc.ma = ma; usbc.pd = pd; }
static bool speakers(void) { return pins[AMP_PDN_N] && (amp[0][3] & 3) == 3 && (amp[1][3] & 3) == 3; }
static void tone(float hz, float level) {                             // the same block over and over: hz must be a multiple of 1000
    for (int i = 0; i < BLOCK; i++) in_usb[2 * i] = in_usb[2 * i + 1] = (int32_t)(level * 2147483000.0 * sin(2 * 3.14159265358979 * hz * i / FS));
}

static void app_tests(void) {
    fresh("off and unplugged: sleeps, with the charger in a safe state");
    app_init(); OK(sleeps(20000)); OK(!pins[CHG_CE_N]);

    fresh("button: on, both amplifiers play, button again: off and asleep");
    app_init(); click(BTN_POWER_N); run(3000); OK(speakers()); OK(!pins[HP_RELAY]);
    click(BTN_POWER_N); OK(!pins[AMP_PDN_N] && !audio_on); OK(sleeps(20000));

    fresh("woken by the button, which is still held: stays on after release");
    button_woke = true; pins[BTN_POWER_N] = false; app_init(); run(600); pins[BTN_POWER_N] = true; run(3000); OK(speakers());

    fresh("plain 5 V source: 0.5 A and no more");
    app_init(); plug(5000, 500, false); run(20000); OK(input_limit_ma() == 430); OK(!pins[CHG_CE_N] && chg[0x0F] & 0x20); OK(usb_on); OK(get16(3) == 200);
    pin_ma = 570; usbc.in = false; run(1000); plug(5000, 500, false); run(3000); OK(input_limit_ma() == 500); OK(!pins[CHG_CE_N]);

    fresh("20 V 3 A source: limit goes up, and drops at once when unplugged");
    app_init(); plug(20000, 3000, true); run(5000); OK(input_limit_ma() == 2850); OK(chg[5] == 180);
    usbc.in = false; run(3); OK(input_limit_ma() == 430); OK(!usb_on);
    plug(5000, 500, false); run(5000); OK(input_limit_ma() == 430); OK(chg[5] <= 44);

    fresh("20 V source falls back to 5 V without a gap: the 18 V floor goes");
    app_init(); plug(20000, 3000, true); run(5000); chg[0x14] |= 2; put16(6, 43); plug(5000, 500, false); run(2000); OK(chg[5] == 44 && input_limit_ma() == 430);

    fresh("5 A source: 3 A is the most it uses");
    app_init(); plug(20000, 5000, true); run(5000); OK(input_limit_ma() == 2850);

    fresh("source changes from 3 A to 1.5 A");
    app_init(); plug(20000, 3000, true); run(5000);
    chg[0x14] |= 2; usbc.ma = 1500; put16(6, 50); run(3000); OK(input_limit_ma() == 1420);

    fresh("charger loses its settings (its watchdog ran out): all set again within 2 s");
    app_init(); plug(20000, 3000, true); run(5000); { uint8_t k = chg[0x14]; chg_reset(); chg[0x14] = k | 2; } run(3000);
    OK(get16(1) <= 1664 && get16(3) == 200 && chg[0x0F] == 0x22 && input_limit_ma() == 2850);

    fresh("charger says 3 cells: no charging");
    chg[0x0A] = 0xA3; app_init(); plug(20000, 3000, true); run(5000); OK(pins[CHG_CE_N]);

    fresh("first charge is a full one, then 20 normal ones");
    app_init(); plug(20000, 3000, true); run(3000); OK(get16(1) == 1664);
    for (int i = 0; i < 43; i++) {
        batt_v = get16(1) / 100.0f; run(2500);
        OK(i % 21 == 0 ? get16(1) == 1664 : get16(1) == 1640);
        batt_v = 15; run(2500);
    }

    fresh("battery switch off: no charging status, blue light, no sleep while plugged in");
    app_init(); batt_in = false; plug(20000, 3000, true); OK(!sleeps(30000));

    fresh("battery runs down while playing: off at 12 V after 5 s, at once at 11.2 V");
    app_init(); click(BTN_POWER_N); run(3000); OK(speakers()); batt_v = 11.9f; run(3000); OK(speakers()); run(5000); OK(!pins[AMP_PDN_N]);
    batt_v = 12.3f; click(BTN_POWER_N); run(500); OK(!audio_on);
    batt_v = 13; click(BTN_POWER_N); run(3000); OK(speakers()); batt_v = 11; run(1100); OK(!audio_on); run(300); OK(!pins[LED_R_N]);

    fresh("battery runs down with a small charger plugged in: off as well");
    app_init(); plug(15000, 1000, true); run(3000); click(BTN_POWER_N); run(3000); OK(speakers()); chg[0x0F] &= 0xDF; batt_v = 11; run(1200); OK(!audio_on);

    fresh("poor source switches the input off: settings stay, tried again after a minute");
    app_init(); plug(5000, 500, false); run(3000); chg[0x0F] |= 4; run(30000); OK(chg[0x0F] & 4); run(35000); OK(!(chg[0x0F] & 4));

    fresh("heat warning: quieter, and back when it has passed");
    app_init(); click(BTN_POWER_N); knob = 200; usb_play = true; tone(1000, 1); run(45000); int cool = peak_front;      // the 10 s average has settled
    latched_hot[0] = latched_hot[1] = true; amp[0][0x73] = amp[1][0x73] = 1; run(3000); int hot = peak_front; OK(hot < cool * 95 / 100);
    latched_hot[0] = latched_hot[1] = false; run(30000); printf("  front level %d, hot %d, after %d\n", cool, hot, peak_front); OK(peak_front > cool * 97 / 100);

    fresh("on again after a long quiet spell: stays on");
    app_init(); click(BTN_POWER_N); OK(sleeps(16 * 60000)); app_init(); click(BTN_POWER_N); run(10000); OK(audio_on);

    fresh("charger stops answering while playing: off, light on, no charging allowed by chance");
    app_init(); click(BTN_POWER_N); run(3000); chg_gone = true; run(2500); OK(!audio_on);
    chg_gone = false; run(2500); click(BTN_POWER_N); run(3000); OK(speakers());

    fresh("woofer amplifier does not take the parallel mode: it never starts, the front pair plays");
    pbtl_stuck = true; app_init(); click(BTN_POWER_N); run(20000); OK(amp_starts[1] == 0); OK((amp[0][3] & 3) == 3);

    fresh("woofer amplifier missing: the front pair plays");
    amp_gone[1] = true; app_init(); click(BTN_POWER_N); run(10000); OK((amp[0][3] & 3) == 3);

    fresh("woofer amplifier resets itself while playing: restarted in parallel mode");
    app_init(); click(BTN_POWER_N); run(3000); memset(amp[1], 0, 256); amp[1][3] = 0x10; run(4000); OK(speakers()); OK(amp_starts[1] == 2);

    fresh("short on the front outputs: three more tries, then no more");
    app_init(); click(BTN_POWER_N); run(3000);
    for (int i = 0; i < 30000; i++) { if ((amp[0][3] & 3) == 3) amp[0][0x70] = 1; run(1); }
    OK(amp_starts[0] <= 4); OK((amp[1][3] & 3) == 3);

    fresh("headphones: speakers off first, relay last. Unplugged: speakers again");
    app_init(); click(BTN_POWER_N); run(3000); pins[HP635_DET] = true; run(200); OK(!pins[HP_RELAY]); run(1500);
    OK(pins[HP_RELAY] && !pins[AMP_PDN_N]);
    usb_play = true; tone(1000, 1); knob = 200; run(1000); OK(peak_ph > 8300000);
    pins[HP35_DET] = true; run(1000); OK(peak_ph < 5300000 && peak_ph > 5200000);
    pins[HP35_DET] = pins[HP635_DET] = false; run(3000); OK(!pins[HP_RELAY] && !pins[HP_EN] && speakers()); OK(peak_front < 240000 && peak_front > 200000);

    fresh("4.4 mm socket: ignored until its switch is known");
    pins[BAL_DET] = true; app_init(); click(BTN_POWER_N); run(3000); OK(speakers());

    fresh("no crystal: charges, does not switch on");
    crystal = false; app_init(); plug(5000, 500, false); run(5000); click(BTN_POWER_N); run(2000); OK(!audio_on); OK(chg[0x0F] & 0x20); OK(!usb_on);

    fresh("quiet on battery: off after 15 minutes. With sound: stays on");
    app_init(); click(BTN_POWER_N); usb_play = true; tone(1000, 0.01f); run(16 * 60000); OK(audio_on); usb_play = false; memset(in_usb, 0, sizeof in_usb); OK(sleeps(16 * 60000)); OK(!audio_on);

    fresh("too much battery current: the power limit comes down");
    app_init(); click(BTN_POWER_N); knob = 200; usb_play = true; tone(1000, 1); run(5000); int before = peak_front;
    ibat = -5800; run(9000); OK(audio_on && peak_front < before * 9 / 10); run(6000); OK(!audio_on);

    fresh("I2C bus dead at start: no sound, tries for ever, sleeps");
    bus_dead = true; app_init(); click(BTN_POWER_N); OK(!audio_on); OK(sleeps(20000));
}

// ---- sound ----
static double level_at(double hz, float vol, int which, double *worst) {  // volts out for a full-scale sine
    dsp_init(); dsp_volume(vol, vol, false); dsp_headphone_limit(0); dsp_supply(16, 100); dsp_output(which == 2 ? SOUND_HEADPHONES : SOUND_SPEAKERS);
    double sum = 0, top = 0; int n = 0;
    for (int b = 0; b < 3000; b++) {
        int32_t in[2 * BLOCK];
        for (int i = 0; i < BLOCK; i++) in[2 * i] = in[2 * i + 1] = (int32_t)(2147483000.0 * sin(2 * 3.14159265358979 * hz * (b * BLOCK + i) / FS));
        dsp_run(in, 1, fr, wo, ph);
        for (int i = 0; i < BLOCK; i++) {
            double v = (which == 0 ? fr : which == 1 ? wo : ph)[2 * i] / 2147483648.0 * (which == 2 ? 1 : AMP_FULL_V);
            if (fabs(v) > top) top = fabs(v);
            if (b >= 2000) { sum += v * v; n++; }
        }
    }
    if (worst) *worst = top;
    return sqrt(2 * sum / n);
}
static double DB(double x) { return 20 * log10(x); }
static void dsp_tests(void) {
    test_name = "crossover"; printf("- crossover, level and limits\n");
    double f1k = level_at(1000, -20, 0, 0), f100 = level_at(100, -20, 0, 0), w50 = level_at(60, -20, 1, 0), w100 = level_at(100, -20, 1, 0), w1k = level_at(1000, -20, 1, 0);
    printf("   front 1 kHz %.2f V, 100 Hz %.1f dB. woofer 60 Hz %.2f V, 100 Hz %.1f dB, 1 kHz %.1f dB\n", f1k, DB(f100 / f1k), w50, DB(w100 / f1k), DB(w1k / f1k));
    OK(fabs(f1k - 1.4) < 0.02); OK(fabs(DB(f100 / f1k) + 6) < 0.3); OK(fabs(DB(w100 / f1k) - WOOFER_GAIN_DB + 6) < 0.5); OK(DB(w1k / f1k) < -60);
    double w20 = level_at(20, -20, 1, 0); OK(DB(w20 / w50) < -10);
    for (int hz = 25; hz < 20000; hz = hz * 5 / 4 + 1) {
        double wf, ww, wh; level_at(hz, 0, 0, &wf); level_at(hz, 0, 1, &ww); level_at(hz, 0, 2, &wh);
        OK(wf <= FRONT_MAX_V * 1.001); OK(ww <= WOOFER_MAX_V * 1.001); OK(wh <= 1);
    }
    test_name = "front travel"; printf("- front cone travel at full volume, on the driver model\n");
    double worst = 0;
    for (int hz = 40; hz < 400; hz += 10) {
        double v = level_at(hz, 0, 0, 0), r = hz / FRONT_TRAVEL_HZ, x = v * FRONT_TRAVEL_MM_V / sqrt((1 - r * r) * (1 - r * r) + r * r / (FRONT_TRAVEL_Q * FRONT_TRAVEL_Q));
        if (x > worst) worst = x;
    }
    printf("   at most %.2f mm\n", worst); OK(worst < 3.4);

    test_name = "slow limits"; printf("- average power, supply and battery limits\n");
    dsp_init(); dsp_volume(0, 0, false); dsp_supply(16, 1000); dsp_output(SOUND_SPEAKERS);
    double e = 0; int n = 0;
    srand(1);
    for (int b = 0; b < 90000; b++) {
        int32_t in[2 * BLOCK]; for (int i = 0; i < BLOCK; i++) in[2 * i] = in[2 * i + 1] = (int32_t)(2147483000.0 * sin(2 * 3.14159265358979 * 60 * (b * BLOCK + i) / FS));
        dsp_run(in, 1, fr, wo, ph);
        if (b > 70000) for (int i = 0; i < BLOCK; i++) { double v = wo[2 * i] / 2147483648.0 * AMP_FULL_V; e += v * v / WOOFER_OHM; n++; }
    }
    printf("   woofer, 60 Hz for 90 s: %.1f W\n", e / n); OK(e / n < WOOFER_MAX_W * 1.05 && e / n > WOOFER_MAX_W * 0.9);
    dsp_init(); dsp_volume(0, 0, false); dsp_supply(16, 5); dsp_output(SOUND_SPEAKERS);
    double top = 0;
    for (int b = 0; b < 5000; b++) {
        int32_t in[2 * BLOCK]; for (int i = 0; i < 2 * BLOCK; i++) in[i] = (rand() & 0x7FFF) << 17 ^ (rand() & 0x7FFF) << 2;
        dsp_run(in, 1, fr, wo, ph);
        if (b > 2000) for (int i = 0; i < BLOCK; i++) { double k = AMP_FULL_V / 2147483648.0; top += (fr[2 * i] * k * fr[2 * i] * k + fr[2 * i + 1] * k * fr[2 * i + 1] * k + wo[2 * i] * k * wo[2 * i] * k) / 4; }
    }
    printf("   noise with 5 W allowed: %.1f W\n", top / (2999 * BLOCK)); OK(top / (2999 * BLOCK) < 5.3);

    test_name = "clock trim"; printf("- USB clock trim follows a computer that is 300 ppm off\n");
    for (int off = -300; off <= 300; off += 300) {
        trim_t t = { 0 }; double lev = 160, lo = 1e9, hi = 0;
        for (int i = 0; i < 120000; i++) {
            double in = 48 * (1 + off * 1e-6), out = 48 * (1 + trim_run(&t, (float)(48 * floor(lev / 48 + (i % 7) * 0.1)), 160) * 1e-6);
            (void)in; lev += in - out; if (lev < lo) lo = lev;
            if (lev > hi) hi = lev;
        }
        printf("   %+d ppm: buffer between %.0f and %.0f, ends at %.0f\n", off, lo, hi, lev); OK(lo > 60 && hi < 300);
    }
}

static void small_tests(void) {
    test_name = "pd"; printf("- USB-PD agreement decoding\n");
    supply_t s = pd_decode(400u << 10 | 300, 300u << 10 | 300); OK(s.mv == 20000 && s.ma == 3000);
    s = pd_decode(400u << 10 | 325, 150u << 10 | 150); OK(s.ma == 1500);
    s = pd_decode(0xC0000000u | 400u << 10 | 300, 300u << 10); OK(!s.mv);
    s = pd_decode(0xFFFFFFFFu, 0xFFFFFFFFu); OK(!s.mv);
    s = pd_decode(1020u << 10 | 300, 300u << 10); OK(!s.mv);
}
int main(int n, char **v) { (void)v; loud = n > 1; setvbuf(stdout, 0, _IONBF, 0); small_tests(); app_tests(); dsp_tests(); printf("ALL PASSED, %d checks\n", checks); return 0; }
