// Two TAS5825M amplifiers: 0 is left and right, 1 is the woofer with both halves in parallel (PBTL)
#pragma once
#include <stdbool.h>
#include <stdint.h>
typedef struct { bool lost, tripped, hot; uint8_t raw[4]; } amp_state_t;   // raw: registers 0x70 to 0x73
bool amp_on(int which);                 // the chips' PDN pin is high for 5 ms or more and the clocks run
void amp_off(int which);
amp_state_t amp_poll(int which);
