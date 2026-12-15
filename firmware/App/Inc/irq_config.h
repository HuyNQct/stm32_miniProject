#ifndef STM32_BAREMETAL_IRQ_CONFIG_H
#define STM32_BAREMETAL_IRQ_CONFIG_H

#include <stdint.h>
#include "stm32f10x.h"
#include "dma.h"
#include "usart.h"
#include "exti.h"
#include "rta_protocol.h"
#include "rcc.h"
#include "systick.h"

extern volatile int8_t g_readyHalf_idx;
extern volatile uint16_t g_dmaOverrun_cnt;
extern volatile int8_t g_i2s_need_half;

uint16_t app_getStatusFlags(void);
uint16_t app_getCurrentFs(void);

void app_handleCommand(uint8_t cmd);

void app_processButtonEvent(void);

#endif //STM32_BAREMETAL_IRQ_CONFIG_H
