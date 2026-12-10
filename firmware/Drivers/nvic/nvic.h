#ifndef STM32_BAREMETAL_NVIC_H
#define STM32_BAREMETAL_NVIC_H

#include <stdint.h>
#include "stm32f10x.h"

// IRQn
typedef enum {
    EXTI0_IRQn      = 6,
    EXTI1_IRQn      = 7,
    EXTI2_IRQn      = 8,
    EXTI3_IRQn      = 9,
    EXTI4_IRQn      = 10,
    DMA1_Channel1_IRQn = 11,
    DMA1_Channel2_IRQn = 12,
    DMA1_Channel3_IRQn = 13,
    DMA1_Channel4_IRQn = 14,
    EXTI9_5_IRQn    = 23,
    TIM2_IRQn       = 28,
    TIM3_IRQn       = 29,
    TIM4_IRQn       = 30,
    I2C1_EV_IRQn    = 31,
    I2C1_ER_IRQn    = 32,
    USART1_IRQn     = 37,
    USART2_IRQn     = 38,  
    EXTI15_10_IRQn  = 40,
} IRQn_Type;

void nvic_disableIRQ(IRQn_Type irqn);

void nvic_enableIRQ(IRQn_Type irqn);

void nvic_clearPendingIRQ(IRQn_Type irqn);

#endif //STM32_BAREMETAL_NVIC_H
