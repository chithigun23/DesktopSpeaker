#pragma once
#include <stdbool.h>
#include <stdint.h>
void app_init(void);
void app_tick(void);             // call every millisecond or so
void app_audio_source(const int32_t *usb, const int32_t *aux, int32_t *front, int32_t *woofer, int32_t *phones);   // from the audio interrupt
void app_usb_volume(float db, bool mute);
void app_status(void);           // prints everything
