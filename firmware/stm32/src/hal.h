// What the application needs from the hardware. board.c and audio_hw.c do it on the MCU, tests/sim.c on the PC.
#pragma once
#include <stdbool.h>
#include <stdint.h>

typedef enum {
    AMP_PDN_N, AMP_FAULT_N, ESP_EN, CHG_CE_N, BTN_POWER_N, LED_R_N, LED_G_N, LED_B_N, PLUG_EVENT, AUX_DET, DAC_UNMUTE,
    HP_EN, ENC_A, ENC_B, EN_5V, BAL_DET, BTN_ENC_N, HP35_DET, HP635_DET, HP_RELAY, PIN_COUNT
} pin_t;

typedef enum { BUS_MAIN, BUS_PD } bus_t;   // charger and amplifiers; USB-PD chip

void     pin_set(pin_t p, bool high);
bool     pin_get(pin_t p);
uint32_t now_ms(void);
void     wait_ms(uint32_t t);              // keeps USB and the watchdog going. Short waits only
bool     i2c_write(bus_t b, uint8_t addr, uint8_t reg, const uint8_t *d, uint8_t n);
bool     i2c_read(bus_t b, uint8_t addr, uint8_t reg, uint8_t *d, uint8_t n);

bool     clocks_ok(void);                  // the crystal runs. Without it: charging only, no sound
void     audio_start(void);                // all three I2S buses, zeros until the sound path sends something
void     audio_stop(void);                 // and lets go of every audio pin
int      knob_edges(void);                 // edges since the last call
void     usb_attach(bool on);
bool     usb_playing(void);
bool     debugger_here(void);              // stay awake while one is connected
void     deep_sleep(void);                 // does not return: the next wake is a reset
bool     woke_by_button(void);
uint32_t keep_get(int i);                  // 8 words that survive deep sleep, 0 after a power loss
void     keep_set(int i, uint32_t v);
void     say(const char *fmt, ...) __attribute__((format(printf, 1, 2)));
