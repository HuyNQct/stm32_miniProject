#ifndef STM32_BAREMETAL_RCC_H
#define STM32_BAREMETAL_RCC_H
#include <stdint.h>
#include "stm32f10x.h"

// --- RCC_CR ---
#define RCC_CR_HSION_Msk            (1UL << 0U)
#define RCC_CR_HSIRDY_Msk           (1UL << 1U)
#define RCC_CR_HSEON_Msk            (1UL << 16U)
#define RCC_CR_HSERDY_Msk           (1UL << 17U)
#define RCC_CR_PLLON_Msk            (1UL << 24U)
#define RCC_CR_PLLRDY_Msk           (1UL << 25U)

// --- RCC_CFGR ---
#define RCC_CFGR_SW_Pos             0U
#define RCC_CFGR_SW_Msk             (0x3UL << RCC_CFGR_SW_Pos)
#define RCC_CFGR_SW_HSI             (0x0UL << RCC_CFGR_SW_Pos)
#define RCC_CFGR_SW_HSE             (0x1UL << RCC_CFGR_SW_Pos)
#define RCC_CFGR_SW_PLL             (0x2UL << RCC_CFGR_SW_Pos)

#define RCC_CFGR_SWS_Pos            2U
#define RCC_CFGR_SWS_Msk            (0x3UL << RCC_CFGR_SWS_Pos)
#define RCC_CFGR_SWS_HSI            (0x0UL << RCC_CFGR_SWS_Pos)
#define RCC_CFGR_SWS_HSE            (0x1UL << RCC_CFGR_SWS_Pos)
#define RCC_CFGR_SWS_PLL            (0x2UL << RCC_CFGR_SWS_Pos)

#define RCC_CFGR_HPRE_Pos           4U
#define RCC_CFGR_HPRE_Msk           (0xFUL << RCC_CFGR_HPRE_Pos)
#define RCC_CFGR_HPRE_DIV1          (0x0UL << RCC_CFGR_HPRE_Pos)
#define RCC_CFGR_HPRE_DIV2          (0x8UL << RCC_CFGR_HPRE_Pos)
#define RCC_CFGR_HPRE_DIV4          (0x9UL << RCC_CFGR_HPRE_Pos)
#define RCC_CFGR_HPRE_DIV8          (0xAUL << RCC_CFGR_HPRE_Pos)
#define RCC_CFGR_HPRE_DIV16         (0xBUL << RCC_CFGR_HPRE_Pos)
#define RCC_CFGR_HPRE_DIV64         (0xCUL << RCC_CFGR_HPRE_Pos)
#define RCC_CFGR_HPRE_DIV128        (0xDUL << RCC_CFGR_HPRE_Pos)
#define RCC_CFGR_HPRE_DIV256        (0xEUL << RCC_CFGR_HPRE_Pos)
#define RCC_CFGR_HPRE_DIV512        (0xFUL << RCC_CFGR_HPRE_Pos)

#define RCC_CFGR_PPRE1_Pos          8U
#define RCC_CFGR_PPRE1_Msk          (0x7UL << RCC_CFGR_PPRE1_Pos)
#define RCC_CFGR_PPRE1_DIV1         (0x0UL << RCC_CFGR_PPRE1_Pos)
#define RCC_CFGR_PPRE1_DIV2         (0x4UL << RCC_CFGR_PPRE1_Pos)
#define RCC_CFGR_PPRE1_DIV4         (0x5UL << RCC_CFGR_PPRE1_Pos)
#define RCC_CFGR_PPRE1_DIV8         (0x6UL << RCC_CFGR_PPRE1_Pos)
#define RCC_CFGR_PPRE1_DIV16        (0x7UL << RCC_CFGR_PPRE1_Pos)

#define RCC_CFGR_PPRE2_Pos          11U
#define RCC_CFGR_PPRE2_Msk          (0x7UL << RCC_CFGR_PPRE2_Pos)
#define RCC_CFGR_PPRE2_DIV1         (0x0UL << RCC_CFGR_PPRE2_Pos)
#define RCC_CFGR_PPRE2_DIV2         (0x4UL << RCC_CFGR_PPRE2_Pos)
#define RCC_CFGR_PPRE2_DIV4         (0x5UL << RCC_CFGR_PPRE2_Pos)
#define RCC_CFGR_PPRE2_DIV8         (0x6UL << RCC_CFGR_PPRE2_Pos)
#define RCC_CFGR_PPRE2_DIV16        (0x7UL << RCC_CFGR_PPRE2_Pos)

#define RCC_CFGR_ADCPRE_Pos         14
#define RCC_CFGR_ADCPRE_Msk         (0x3UL << RCC_CFGR_ADCPRE_Pos)
#define RCC_CFGR_ADCPRE_DIV2        (0x0UL << RCC_CFGR_ADCPRE_Pos)
#define RCC_CFGR_ADCPRE_DIV4        (0x1UL << RCC_CFGR_ADCPRE_Pos)
#define RCC_CFGR_ADCPRE_DIV6        (0x2UL << RCC_CFGR_ADCPRE_Pos)
#define RCC_CFGR_ADCPRE_DIV8        (0x3UL << RCC_CFGR_ADCPRE_Pos)

#define RCC_CFGR_PLLSRC_Pos         16U
#define RCC_CFGR_PLLSRC_Msk         (1UL << RCC_CFGR_PLLSRC_Pos)
#define RCC_CFGR_PLLSRC_HSI         (0UL << RCC_CFGR_PLLSRC_Pos)
#define RCC_CFGR_PLLSRC_HSE         (1UL << RCC_CFGR_PLLSRC_Pos)

#define RCC_CFGR_PLLMUL_Pos         18U
#define RCC_CFGR_PLLMUL_Msk         (0xFUL << RCC_CFGR_PLLMUL_Pos)
#define RCC_CFGR_PLLMUL_4           (0x2UL << RCC_CFGR_PLLMUL_Pos)
#define RCC_CFGR_PLLMUL_5           (0x3UL << RCC_CFGR_PLLMUL_Pos)
#define RCC_CFGR_PLLMUL_6           (0x4UL << RCC_CFGR_PLLMUL_Pos)
#define RCC_CFGR_PLLMUL_7           (0x5UL << RCC_CFGR_PLLMUL_Pos)
#define RCC_CFGR_PLLMUL_8           (0x6UL << RCC_CFGR_PLLMUL_Pos)
#define RCC_CFGR_PLLMUL_9           (0x7UL << RCC_CFGR_PLLMUL_Pos)
#define RCC_CFGR_PLLMUL_6_5         (0xDUL << RCC_CFGR_PLLMUL_Pos)

// --- RCC_AHBENR ---
#define RCC_AHBENR_CRCEN_Msk        (1UL << 6U)
#define RCC_AHBENR_DMA1EN_Msk       (1UL << 0U)
#define RCC_AHBENR_DMA2EN_Msk       (1UL << 1U)

// --- RCC_APB2ENR ---
#define RCC_APB2ENR_AFIOEN_Msk      (1UL << 0U)
#define RCC_APB2ENR_IOPAEN_Msk      (1UL << 2U)
#define RCC_APB2ENR_IOPBEN_Msk      (1UL << 3U)
#define RCC_APB2ENR_IOPCEN_Msk      (1UL << 4U)
#define RCC_APB2ENR_ADC1EN_Msk      (1UL << 9U)
#define RCC_APB2ENR_ADC2EN_Msk      (1UL << 10U)
#define RCC_APB2ENR_TIM1EN_Msk      (1UL << 11U)
#define RCC_APB2ENR_SPI1EN_Msk      (1UL << 12U)
#define RCC_APB2ENR_USART1EN_Msk    (1UL << 14U)

// --- RCC_APB1ENR ---
#define RCC_APB1ENR_TIM2EN_Msk      (1UL << 0U)
#define RCC_APB1ENR_TIM3EN_Msk      (1UL << 1U)
#define RCC_APB1ENR_TIM4EN_Msk      (1UL << 2U)
#define RCC_APB1ENR_SPI2EN_Msk      (1UL << 14U)
#define RCC_APB1ENR_USART2EN_Msk    (1UL << 17U)
#define RCC_APB1ENR_I2C1EN_Msk      (1UL << 21U)


typedef enum
{
    RCC_Peri_AFIO, RCC_Peri_GPIOA, RCC_Peri_GPIOB, RCC_Peri_GPIOC, RCC_Peri_ADC1, RCC_Peri_ADC2, RCC_Peri_TIM1, RCC_Peri_SPI1, RCC_Peri_USART1,
    RCC_Peri_TIM2, RCC_Peri_SPI2, RCC_Peri_USART2, RCC_Peri_I2C1, RCC_Peri_DMA1, RCC_Peri_DMA2, RCC_Peri_TIM3, RCC_Peri_TIM4, RCC_Peri_CRC
} RCC_Peri;

void rcc_periphClockEnable(RCC_Peri periph);
void rcc_periphClockDisable(RCC_Peri periph);
void rcc_maxSysClk_HSE();
uint32_t rcc_getSysClkFreq();
uint32_t rcc_getHCLKFreq();
uint32_t rcc_getPCLK1Freq();
uint32_t rcc_getPCLK2Freq();

#endif //STM32_BAREMETAL_RCC_H
