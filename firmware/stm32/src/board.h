#pragma once
#include <stdbool.h>
#include "stm32h5xx.h"
#define PLL2_FRAC 1245u                 // 8 MHz x (49 + 1245/8192) / 8 = 49.152 MHz. One step is 2.48 ppm
void board_init(void);
void watchdog_feed(void);
void pins_init(void);
void pin_mode(GPIO_TypeDef *g, int n, uint32_t mode, bool od, uint32_t af, uint32_t speed);
void pin_af(GPIO_TypeDef *g, int n, int af, bool od);
void pin_float(GPIO_TypeDef *g, int n);
void usb_poll(void);
void usb_start(void);
int  usb_take(int32_t *stereo, int frames);   // from the audio interrupt: frames given, 0 while not playing
enum { USB_TARGET = 160 };               // frames kept in hand: 3.3 ms
int  usb_level(void);
uint32_t audio_load_pct(void);          // worst since the last call
