#ifndef STM32_BAREMETAL_EXTI_H
#define STM32_BAREMETAL_EXTI_H

#include <stdint.h>
#include "stm32f10x.h"

#define EXTI_LINE_Msk(LINE)         (1UL << (LINE))
#define AFIO_EXTICR_Msk(LINE)       (0xFUL << (((LINE) & 0x3U) * 4U))
#define AFIO_EXTICR_Val(LINE, PORT) (((uint32_t)(PORT) & 0xFUL) << (((LINE) & 0x3U) * 4U))

typedef enum {
    EXTI_PORT_A = 0x0U,
    EXTI_PORT_B = 0x1U,
    EXTI_PORT_C = 0x2U,
    EXTI_PORT_D = 0x3U
} EXTI_Port;

typedef enum {
    EXTI_TRIG_RISING  = 0x1U,
    EXTI_TRIG_FALLING = 0x2U,
    EXTI_TRIG_BOTH    = 0x3U
} EXTI_Trigger;

void exti_config(uint8_t line, EXTI_Port port, EXTI_Trigger trig);
void exti_enable(uint8_t line);
void exti_disable(uint8_t line);
uint8_t exti_isPending(uint8_t line);
void exti_clearPending(uint8_t line);

#endif // STM32_BAREMETAL_EXTI_H