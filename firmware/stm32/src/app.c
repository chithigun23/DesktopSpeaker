// What the speaker does: on and off, charging, output choice, protection. No register or chip detail here
#include <stdbool.h>
#include <string.h>
#include "app.h"
#include "amp.h"
#include "charger.h"
#include "config.h"
#include "dsp.h"
#include "hal.h"
#include "pd.h"

enum { KEEP_MAGIC, KEEP_CHARGES, KEEP_SPK, KEEP_HP };
#define MAGIC 0x53504B32u

typedef enum { OUT_NONE, OUT_SPEAKERS, OUT_PHONES } out_t;
static struct {
    bool on, plugged, charger_ok, mute, low, gave_up;
    out_t out;
    charger_t c;
    supply_t src, seen;          // what we told the charger, and the last reading
    int spk_db, hp_db;
    float usb_db; bool usb_mute;
    uint8_t amp_up, amp_tries;   // bit per amplifier
    uint32_t t_10, t_100, t_1000, t_on, t_off, t_low, t_retry, t_out;
    float trim;                  // slow correction from the measured battery current
    int knob;
    bool was_done;
    int seen_n;
} a;

typedef struct { bool level, down; uint8_t n; bool armed; } button_t;
static button_t power, press;
static bool clicked(button_t *b, bool down) {            // every 10 ms. True once, on release. A press from before start-up does not count
    if (down == b->level) { if (b->n < 3) b->n++; } else { b->level = down; b->n = 0; }
    if (b->n < 3 || b->level == b->down) { if (b->n >= 3 && !b->level) b->armed = true; return false; }
    b->down = b->level;
    if (!b->down) { bool ok = b->armed; b->armed = true; return ok; }
    return false;
}
static bool past(uint32_t *t, uint32_t ms) { uint32_t n = now_ms(); if (n - *t < ms) return false; *t = n; return true; }

static void volume(void) { dsp_volume(a.spk_db + a.usb_db, a.hp_db + a.usb_db, a.mute || a.usb_mute); }

// ---- outputs ----
static void amps_down(void) {
    if (pin_get(AMP_PDN_N)) { amp_off(0); amp_off(1); }
    pin_set(AMP_PDN_N, false);
    a.amp_up = 0;
}
static void amps_try(void) {
    if (!a.amp_up) {                                     // a fresh start for both, with the clocks after PDN as the data sheet says
        audio_stop();
        pin_set(AMP_PDN_N, false); wait_ms(10);
        pin_set(AMP_PDN_N, true); wait_ms(10);
        audio_start(); wait_ms(5);
    }
    for (int i = 0; i < 2; i++) if (BENCH_AMPS & 1 << i && !(a.amp_up & 1 << i) && amp_on(i)) a.amp_up |= 1 << i;
}
static void out_change(out_t to) {
    if (a.out == to) return;
    // everything off first: fade, then the relay and the amplifiers, whichever were on
    dsp_output(SOUND_OFF);
    if (a.out != OUT_NONE) wait_ms(DSP_CHANGE_MS);
    pin_set(HP_RELAY, false);
    amps_down();
    if (a.out == OUT_PHONES) { wait_ms(10); pin_set(DAC_UNMUTE, false); wait_ms(5); pin_set(HP_EN, false); }
    a.out = to;
    a.t_out = now_ms();
    if (to == OUT_PHONES) { pin_set(HP_EN, true); wait_ms(20); pin_set(DAC_UNMUTE, true); }     // the relay follows in tick_10
    if (to == OUT_SPEAKERS) {
        a.amp_tries = 0; a.gave_up = false;
        amps_try();
        a.t_retry = now_ms();
        dsp_output(SOUND_SPEAKERS);
    }
    say("output: %s", to == OUT_PHONES ? "headphones" : to == OUT_SPEAKERS ? "speakers" : "none");
}
// The other two sockets have a filter on the board. This one is read every 10 ms and must stay the same for 200 ms
static bool balanced_in(void) {
    static bool is; static int n;
    bool now = BAL_DET_PLUGGED >= 0 && pin_get(BAL_DET) == (BAL_DET_PLUGGED == 1);
    if (now == is) n = 0; else if (++n >= 20) { is = now; n = 0; }
    return is;
}

// ---- on and off ----
static float source_watts(void) { return a.plugged && a.c.power_good ? a.src.mv * (float)a.src.ma * 0.8e-6f : 0; }
static bool enough_power(void) {
    if (!a.charger_ok) return false;
    if (source_watts() >= 12) return true;
    return !a.c.battery_off && a.c.vbat_mv >= BATT_START_MV;
}
static void turn_on(void) {
    if (a.on) return;
    if (!clocks_ok() || !enough_power()) { a.low = a.charger_ok; a.t_low = now_ms(); say("not switching on: %s", clocks_ok() ? "power" : "no crystal"); return; }
    say("on");
    a.on = true; a.low = false; a.mute = false; a.trim = 1;
    pin_set(EN_5V, true);
    wait_ms(30);                                         // +5V, then +3V3A
    audio_start();
    a.t_on = a.t_1000 = now_ms();
    volume();
}
static void turn_off(const char *why) {
    if (!a.on) return;
    say("off: %s", why);
    out_change(OUT_NONE);
    audio_stop();
    a.on = false;
    a.t_off = now_ms();
}
static void sleep_now(void) {
    say("deep sleep");
    pin_set(CHG_CE_N, false);
    charger_sleep();
    pin_set(LED_R_N, true); pin_set(LED_G_N, true); pin_set(LED_B_N, true);
    pin_set(EN_5V, false);
    usb_attach(false);
    deep_sleep();
}

// ---- charging ----
static void unplugged(void) {
    charger_input(0, 0);
    a.src = a.seen = (supply_t){ 0, 0 }; a.seen_n = 0;
    usb_attach(false);
}
static void follow_source(void) {                        // every 100 ms while plugged in
    supply_t s;
    if (!pd_read(&s)) s = (supply_t){ 0, 0 };
    if (s.mv == a.seen.mv && s.ma == a.seen.ma) { if (a.seen_n < 100) a.seen_n++; } else { a.seen = s; a.seen_n = 0; }
    if (s.mv == a.src.mv && s.ma == a.src.ma) return;
    // less power: at once. More: when it has stayed the same for 300 ms and the charger sees the voltage
    bool less = !s.mv || (uint32_t)s.mv * s.ma < (uint32_t)a.src.mv * a.src.ma || s.ma < a.src.ma;
    if (less && a.src.mv) { charger_input(0, 0); a.src = (supply_t){ 0, 0 }; say("source: %d mV %d mA now", s.mv, s.ma); }
    if (!s.mv || a.seen_n < 3 || !a.charger_ok || !a.c.power_good) return;
    if (a.c.vbus_mv < s.mv * 9 / 10 || a.c.vbus_mv > s.mv * 11 / 10) return;
    if (charger_input(s.mv, s.ma)) { a.src = s; say("source: %d mV %d mA", s.mv, s.ma); }
}
static bool full_charge_due(void) { return keep_get(KEEP_CHARGES) >= CHG_FULL_EVERY; }
static void battery(void) {                              // every second
    if (!a.charger_ok || !charger_poll(&a.c)) {
        // the settings are not certain, so set everything again. That also puts the input back to 0.5 A
        a.src = (supply_t){ 0, 0 };
        a.c = (charger_t){ 0 };
        a.charger_ok = charger_init(BENCH_CHARGE) && charger_full(full_charge_due()) && charger_poll(&a.c);
        if (!a.charger_ok) { say("charger: not answering or not set"); if (a.on) turn_off("no battery measurement"); return; }
    }
    if (a.c.done && !a.was_done) {
        keep_set(KEEP_CHARGES, full_charge_due() ? 0 : keep_get(KEEP_CHARGES) + 1);
        say("charged, %u since the last full one", (unsigned)keep_get(KEEP_CHARGES));
    }
    if (!a.c.done && a.was_done) charger_full(full_charge_due());          // for the next charge, never in the middle of one
    a.was_done = a.c.done;
}

static void protect(void) {                              // every second while on
    float vbat = a.c.vbat_mv / 1000.0f, w;
    uint32_t n = now_ms();
    // also with a source: the battery helps out when it is too small, and the chip does not report that current
    if (a.c.battery_off || a.c.vbat_mv >= BATT_OFF_MV || (a.c.charging && a.c.vbat_mv >= BATT_CUT_MV)) a.t_low = n;
    else if (a.c.vbat_mv < BATT_CUT_MV || n - a.t_low > 5000) { a.low = true; a.t_low = n; turn_off("battery low"); return; }

    // power for the loudspeakers: what the battery path carries, less at a low battery
    if (a.c.battery_off) w = source_watts();
    else {
        float amps = BATT_MAX_A, f = (vbat - BATT_OFF_MV / 1000.0f) / ((BATT_TAPER_MV - BATT_OFF_MV) / 1000.0f);
        if (f < 1) amps *= 0.5f + 0.5f * (f > 0 ? f : 0);
        w = amps * vbat;
    }
    if (-a.c.ibat_ma > BATT_TRIM_MA) {
        if (a.trim <= 0.2f) { turn_off("battery current stays too high"); return; }     // it is not the loudspeakers, then
        a.trim *= 0.85f;
    }
    else if (a.trim < 1) a.trim = a.trim * 1.02f > 1 ? 1 : a.trim * 1.02f;
    if (a.trim < 0.2f) a.trim = 0.2f;
    w = (w - BASE_POWER_W) * AMP_EFFICIENCY * a.trim;

    if (a.out == OUT_SPEAKERS) for (int i = 0; i < 2; i++) if (a.amp_up & 1 << i) {
        amp_state_t s = amp_poll(i);
        if (s.hot) w *= 0.5f;
        if (s.lost || s.tripped) {
            say("amp %d: %s %02x %02x %02x %02x", i, s.lost ? "settings lost" : "tripped", s.raw[0], s.raw[1], s.raw[2], s.raw[3]);
            amp_off(i);
            a.amp_up &= ~(1 << i);
            a.t_retry = n;
        }
    }
    if (a.out == OUT_SPEAKERS && a.amp_up != BENCH_AMPS && !a.gave_up && n - a.t_retry > 900) {
        if (a.amp_tries++ >= 3) { a.gave_up = true; say("amp: given up until the next switch-on"); }
        else amps_try();
        a.t_retry = now_ms();
    }
    dsp_supply(a.c.vsys_mv / 1000.0f, w);
    if (!a.c.power_good && dsp_quiet_ms() > QUIET_OFF_MS && n - a.t_on > QUIET_OFF_MS) turn_off("quiet");
}

static void light(void) {
    static const uint8_t RED = 1, GREEN = 2, BLUE = 4;
    bool blink = now_ms() / 500 & 1; uint8_t c = 0;
    if (!a.charger_ok || a.c.fault || !clocks_ok() || (a.on && a.out == OUT_SPEAKERS && (a.gave_up || BENCH_AMPS != 3))) c = blink ? RED : 0;
    else if (a.low && now_ms() - a.t_low < 15000) c = RED;
    else if (a.on) c = a.mute ? (blink ? GREEN : 0) : a.out == OUT_PHONES ? BLUE : GREEN;
    else if (a.c.power_good) c = a.c.battery_off ? (blink ? BLUE : 0) : a.c.charging ? RED | GREEN : a.c.done ? GREEN : 0;
    pin_set(LED_R_N, !(c & RED)); pin_set(LED_G_N, !(c & GREEN)); pin_set(LED_B_N, !(c & BLUE));
}

static void tick_10(void) {
    if (clicked(&power, !pin_get(BTN_POWER_N))) { if (a.on) turn_off("button"); else turn_on(); }
    if (!a.on) return;
    if (clicked(&press, !pin_get(BTN_ENC_N))) { a.mute = !a.mute; volume(); }
    a.knob += knob_edges();
    int d = a.knob / KNOB_EDGES_PER_CLICK;
    if (d) {
        a.knob -= d * KNOB_EDGES_PER_CLICK;
        int *v = a.out == OUT_PHONES ? &a.hp_db : &a.spk_db;
        *v = *v + d > 0 ? 0 : *v + d < VOL_MIN_DB ? VOL_MIN_DB : *v + d;
        keep_set(KEEP_SPK, (uint32_t)-a.spk_db); keep_set(KEEP_HP, (uint32_t)-a.hp_db);
        a.mute = false;
        volume();
        say("volume %d dB", *v);
    }
    // the sockets' switches settle in 0.5 s, and only have their supply while the speaker is on
    if (now_ms() - a.t_on < 1000) return;
    bool j35 = pin_get(HP35_DET), bal = balanced_in(), full = pin_get(HP635_DET);
    out_t to = j35 || full || bal ? OUT_PHONES : OUT_SPEAKERS;
    dsp_headphone_limit(bal ? HP_BAL_LIMIT_DB : j35 ? HP_35_LIMIT_DB : 0);
    if (to != a.out) out_change(to);
    if (a.out == OUT_PHONES && !pin_get(HP_RELAY) && now_ms() - a.t_out > HP_SETTLE_MS) { pin_set(HP_RELAY, true); wait_ms(10); dsp_output(SOUND_HEADPHONES); }
}

void app_init(void) {
    memset(&a, 0, sizeof a); power = press = (button_t){ 0 };
    a.trim = 1; a.t_off = now_ms();
    if (keep_get(KEEP_MAGIC) != MAGIC) {                  // the battery switch was off: first charge is a full one
        keep_set(KEEP_CHARGES, CHG_FULL_EVERY); keep_set(KEEP_SPK, -VOL_SPK_START_DB); keep_set(KEEP_HP, -VOL_HP_START_DB);
        keep_set(KEEP_MAGIC, MAGIC);
    }
    a.spk_db = -(int)(keep_get(KEEP_SPK) % (1 - VOL_MIN_DB)); a.hp_db = -(int)(keep_get(KEEP_HP) % (1 - VOL_MIN_DB));
    if (a.spk_db > VOL_SPK_START_DB) a.spk_db = VOL_SPK_START_DB;        // never start loud
    if (a.hp_db > VOL_HP_START_DB) a.hp_db = VOL_HP_START_DB;
    dsp_init();
    wait_ms(20);                                          // the charger answers 20 ms after power
    battery();
    if (woke_by_button()) { wait_ms(300); battery(); turn_on(); }          // one round of its measurements takes 0.2 s
}

void app_tick(void) {
    bool in = pin_get(PLUG_EVENT);
    if (in != a.plugged) {
        a.plugged = in;
        say(in ? "plugged in" : "unplugged");
        if (!in) unplugged(); else usb_attach(clocks_ok());
        a.t_off = now_ms();
    }
    if (past(&a.t_10, 10)) tick_10();
    if (past(&a.t_100, 100)) {
        if (a.plugged) follow_source();
        // the light and nothing else needs 5 V while the speaker is off and charging
        if (!a.on) pin_set(EN_5V, a.plugged || (a.low && now_ms() - a.t_low < 3000));
        light();
    }
    if (past(&a.t_1000, 1000)) { battery(); if (a.on) protect(); }
    if (a.on || a.plugged || a.c.vbus) a.t_off = now_ms();
    else if (now_ms() - a.t_off > SLEEP_AFTER_MS && !debugger_here()) sleep_now();
}

void app_usb_volume(float db, bool mute) { a.usb_db = db; a.usb_mute = mute; volume(); }

void app_audio_source(const int32_t *usb, const int32_t *aux, int32_t *front, int32_t *woofer, int32_t *phones) {
    static const int32_t none[2 * BLOCK];
    if (usb) dsp_run(usb, 1, front, woofer, phones);
    else if (pin_get(AUX_DET)) dsp_run(aux, 1.995f, front, woofer, phones);
    else dsp_run(none, 0, front, woofer, phones);
}

void app_status(void) {
    const charger_t *c = &a.c;
    say("%s  output %d  amps %d  plugged %d  source %u mV %u mA", a.on ? "ON" : "off", a.out, a.amp_up, a.plugged, a.src.mv, a.src.ma);
    say("battery %u mV %d mA  supply %u mV  input %u mV %d mA  thermistor %u.%u%%  chip %d C", c->vbat_mv, c->ibat_ma, c->vsys_mv, c->vbus_mv, c->ibus_ma,
        c->ts_pct10 / 10, c->ts_pct10 % 10, c->die_c);
    say("charger %s  charging %d  done %d  battery switch %s  status %02x %02x %02x %02x %02x  faults %02x %02x", c->answers ? "ok" : "NO ANSWER", c->charging, c->done,
        c->battery_off ? "OFF" : "on", c->stat[0], c->stat[1], c->stat[2], c->stat[3], c->stat[4], c->bad[0], c->bad[1]);
    say("speaker %d dB  headphones %d dB  mute %d  into speakers %d mW  usb %d", a.spk_db, a.hp_db, a.mute, (int)(dsp_watts() * 1000), usb_playing());
    say("pins: 3.5 %d  6.35 %d  4.4 %d  aux %d  fault_n %d  crystal %d", pin_get(HP35_DET), pin_get(HP635_DET), pin_get(BAL_DET), pin_get(AUX_DET), pin_get(AMP_FAULT_N), clocks_ok());
}
