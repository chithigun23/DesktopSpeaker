// BQ25798 charger: safe settings, input limit, measurements
#pragma once
#include <stdbool.h>
#include <stdint.h>

typedef struct {
    bool answers, vbus, power_good, battery_off, charging, done, too_hot, fault;
    uint16_t vbus_mv, vbat_mv, vsys_mv, ts_pct10;
    int16_t ibus_ma, ibat_ma;   // battery current: negative is discharge
    int8_t die_c;
    uint8_t stat[5], bad[2];    // raw REG1B-1F and REG20-21
} charger_t;

bool charger_init(bool allow_charge);        // sets everything, reads it back. Input limit goes to the safe 0.5 A
bool charger_input(uint16_t mv, uint16_t ma);  // the source gives this much. mv 0: unknown, back to the safe 0.5 A
bool charger_allow(bool charge);
bool charger_full(bool full);                // aim for the full or the normal voltage
bool charger_poll(charger_t *c);             // once a second: feeds the chip's watchdog, checks the settings, measures
void charger_sleep(void);                    // before deep sleep
