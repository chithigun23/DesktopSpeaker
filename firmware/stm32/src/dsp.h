// The sound path: crossover, limiters, volume. Plain C, also runs on the PC (tests)
#pragma once
#include <stdbool.h>
#include <stdint.h>

enum { FS = 48000, BLOCK = 48 };            // 1 ms at a time
typedef enum { SOUND_OFF, SOUND_SPEAKERS, SOUND_HEADPHONES } sound_t;

void dsp_init(void);
void dsp_output(sound_t to);                 // fades down, changes over, fades up: allow DSP_CHANGE_MS
enum { DSP_CHANGE_MS = 60 };
void dsp_volume(float speaker_db, float headphone_db, bool mute);
void dsp_headphone_limit(float db);          // loudest full-scale level at the socket in use
void dsp_supply(float amp_volts, float watts);   // amplifier supply now, and power the loudspeakers may take on average
float dsp_watts(void);                       // power into the loudspeakers now, averaged over 0.25 s
uint32_t dsp_quiet_ms(void);                 // how long there has been no sound at the input
void dsp_run(const int32_t *in, float in_gain, int32_t *front, int32_t *woofer, int32_t *phones);  // BLOCK stereo frames

// audio clock trim, in parts per million, from how full the USB buffer is (in samples, once a ms)
typedef struct { float sum, avg; } trim_t;
float trim_run(trim_t *t, float level, float target);
