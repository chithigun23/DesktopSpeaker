// TPS25730D: what the USB-C source has agreed to give
#pragma once
#include <stdbool.h>
#include <stdint.h>
typedef struct { uint16_t mv, ma; } supply_t;     // 0, 0: no agreement
bool pd_read(supply_t *s);                         // false: no answer. Only call while something is plugged in
supply_t pd_decode(uint32_t pdo, uint32_t rdo);
