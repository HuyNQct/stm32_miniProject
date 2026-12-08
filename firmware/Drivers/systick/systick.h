#ifndef STM32_BAREMETAL_SYSTICK_H
#define STM32_BAREMETAL_SYSTICK_H

#include <stdint.h>
#include "stm32f10x.h"

#define SYSTICK_CTRL_ENABLE_Msk     (1UL << 0U)
#define SYSTICK_CTRL_TICKINT_Msk    (1UL << 1U)
#define SYSTICK_CTRL_CLKSOURCE_Msk  (1UL << 2U)
#define SYSTICK_CTRL_COUNTFLAG_Msk  (1UL << 16U)
#define SYSTICK_LOAD_RELOAD_Msk     (0xFFFFFFUL)
#define SYSTICK_VAL_CURRENT_Msk     (0xFFFFFFUL)

void systick_init(uint32_t hclk_hz);
uint32_t systick_getTick(void);
void systick_delayMs(uint32_t ms);

#endif // STM32_BAREMETAL_SYSTICK_H