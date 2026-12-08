#ifndef STM32_BAREMETAL_GPIO_H
#define STM32_BAREMETAL_GPIO_H

#include <stdint.h>
#include "stm32f10x.h"

// --- CRL/CRH ---
#define GPIO_CRL_MODE_Msk(PIN)      (3UL << ((PIN)*4))
#define GPIO_CRL_CNF_Msk(PIN)       (3UL << (((PIN)*4)+2))
#define GPIO_CRH_MODE_Msk(PIN)      (3UL << (((PIN)-8)*4))
#define GPIO_CRH_CNF_Msk(PIN)       (3UL << ((((PIN)-8)*4)+2))

// --- BSRR ---
#define GPIO_BSRR_BS_Msk(PIN)           (1UL << PIN)
#define GPIO_BSRR_BR_Msk(PIN)           (1UL << (PIN+16))

// --- IDR/ODR ---
#define GPIO_IDR_Msk(PIN)           (1UL << PIN)
#define GPIO_ODR_Msk(PIN)           (1UL << PIN)

typedef enum
{
    GPIO_MODE_IN = 0x0U,
    GPIO_MODE_OUT_10MHZ = 0x1U,
    GPIO_MODE_OUT_2MHZ = 0x2U,
    GPIO_MODE_OUT_50MHZ = 0x3U,
} GPIO_MODE;

typedef enum
{
    GPIO_CNF_INPUT_ANALOG = 0x0U,
    GPIO_CNF_INPUT_FLOATING = 0x1U,
    GPIO_CNF_INPUT_PULLUP_DOWN = 0x2U,
} GPIO_IN_CNF;

typedef enum
{
    GPIO_CNF_OUTPUT_PP = 0x0U,
    GPIO_CNF_OUTPUT_OD = 0x1U,
    GPIO_CNF_OUTPUT_ALT_PP = 0x2U,
    GPIO_CNF_OUTPUT_ALT_OD = 0x3U,
} GPIO_OUT_CNF;

void gpio_setOutput(GPIO_TypeDef *GPIOx, uint8_t pin, GPIO_MODE mode, GPIO_OUT_CNF conf);
void gpio_setInput(GPIO_TypeDef *GPIOx, uint8_t pin, GPIO_IN_CNF conf);
void gpio_write(GPIO_TypeDef *GPIOx, uint8_t pin, uint8_t state);
uint8_t gpio_read(GPIO_TypeDef *GPIOx, uint8_t pin);
void gpio_toggle(GPIO_TypeDef *GPIOx, uint8_t pin);

#endif //STM32_BAREMETAL_GPIO_H
