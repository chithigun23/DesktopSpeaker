// Every number that sets how the speaker behaves. Reasons: ../README.md
#pragma once

// ---- for the first power-up: ../README.md ----
#ifndef BENCH_CHARGE
#define BENCH_CHARGE       1       // 0: never charge
#endif
#ifndef BENCH_AMPS
#define BENCH_AMPS         3       // 0 none, 1 front only, 2 woofer only, 3 both
#endif

// ---- battery (4S1P 21700, 16.8 V full) ----
#define CHG_NORMAL_MV      16400   // 4.10 V per cell: a desk speaker sits on its charger, and that ages full cells
#define CHG_FULL_MV        16640   // 4.16 V per cell, now and then, so the pack's balancer (starts near 4.1 V) gets to work
#define CHG_FULL_EVERY     20      // one full charge in this many
#define CHG_MA             2000    // 0.4 C for the 5 Ah cells
#define SRC_DEFAULT_MA     500     // USB source that has not said what it can give
#define SRC_MARGIN_PCT     95      // use this much of what the source offers
#define BATT_OFF_TS_PCT    83      // thermistor input above this: rocker open or pack unplugged (85 % open, 80 % at -20 C)

#define BATT_OFF_MV        12000   // 3.0 V per cell under load: switch off
#define BATT_CUT_MV        11200   // 2.8 V per cell: switch off at once
#define BATT_START_MV      12600   // below this the speaker does not switch on from the battery
#define BATT_TAPER_MV      13200   // from here down to BATT_OFF_MV the power limit falls to half

// ---- battery current: the charger chip carries 6 A RMS, and the fuse does not protect just above that ----
#define BATT_MAX_A         5.2f
#define BATT_TRIM_MA       5500    // measured current above this turns the limit down further
#define AMP_EFFICIENCY     0.88f
#define BASE_POWER_W       3.0f    // everything except the loudspeakers

// ---- loudspeakers (Dayton ND65-4 x 2, Tang Band W3-2052SC) ----
#define FRONT_OHM          4.0f
#define WOOFER_OHM         4.0f
#define FRONT_MAX_V        10.2f   // peak: 7.2 V RMS
#define WOOFER_MAX_V       11.3f   // peak: 8 V RMS
#define FRONT_MAX_W        10.0f   // average over 10 s
#define WOOFER_MAX_W       12.0f
#define FRONT_TRAVEL_MM    3.2f    // its limit is 3.5 mm
#define FRONT_TRAVEL_MM_V  0.639f  // travel per volt at DC, resonance and Q: fitted to the model in
#define FRONT_TRAVEL_HZ    107.0f  // firmware-system-spec-2026-11-01.md section 5.3 (6.6 mm at 100 Hz, 3.8 mm at 150 Hz, 11.1 V)
#define FRONT_TRAVEL_Q     0.876f
#define CROSSOVER_HZ       100.0f
#define SUBSONIC_HZ        45.0f
#define FRONT_FULL_V       14.0f   // front voltage for a full-scale signal at volume 0 dB, before the limiter
#define WOOFER_GAIN_DB     10.0f   // the woofer is about 10 dB less sensitive than the front pair. Trim by measurement
#define SUPPLY_USE         0.90f   // the amplifiers reach this much of their supply

// ---- amplifiers (TAS5825M): 0 dBFS is 29.5 V peak, less the analogue gain setting ----
#define AMP_AGAIN_STEPS    10      // 0.5 dB each
#define AMP_FULL_V         16.59f  // 29.5 V x 10^(-5.0 dB / 20)

// ---- headphones ----
#define HP_35_LIMIT_DB     (-4.0f) // 3.5 mm socket: 32 ohm headphones run the buffer out of current above this
#define HP_BAL_LIMIT_DB    (-9.0f) // 4.4 mm socket: two buffers share each side, so 32 ohm headphones look like 16 to each of them. Calculated, 50 mA a buffer
#define HP_SETTLE_MS       500     // supplies and DAC settle before the relay closes
// The 4.4 mm socket's switch: does the pin go high (1) or low (0) with a plug in? -1: not known yet, socket stays off.
// Find it with the bench checklist, then set it here.
#define BAL_DET_PLUGGED    (-1)

// ---- volume ----
#define VOL_MIN_DB         (-60)
#define VOL_SPK_START_DB   (-30)
#define VOL_HP_START_DB    (-40)
#define AUX_GAIN_DB        6.0f    // phones give about 1 V, the converter takes 2 V
#define KNOB_EDGES_PER_CLICK 2     // EC11E15244G1: 15 pulses and 30 clicks a turn

// ---- times ----
#define SLEEP_AFTER_MS     5000    // off and unplugged for this long: deep sleep
#define QUIET_OFF_MS       (15u * 60u * 1000u)  // on battery with nothing playing: switch off
