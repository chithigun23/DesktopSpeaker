// Just enough of ST's header to run src/pins.c on the PC: the ports are plain memory
#pragma once
#include <stdint.h>
typedef struct { uint32_t MODER, OTYPER, OSPEEDR, PUPDR, IDR, BSRR, AFR[2]; } GPIO_TypeDef;
extern GPIO_TypeDef port[4];
#define GPIOA (&port[0])
#define GPIOB (&port[1])
#define GPIOC (&port[2])
#define GPIOD (&port[3])
#define MODIFY_REG(r, clear, set) ((r) = ((r) & ~(clear)) | (set))
