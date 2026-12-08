#ifndef STM32_BAREMETAL_ADC_H
#define STM32_BAREMETAL_ADC_H

#include <stdint.h>
#include "stm32f10x.h"

// --- ADC_SR ---
#define ADC_SR_EOC_Msk              (1UL << 1U)

// --- ADC_CR1 ---
#define ADC_CR1_SCAN_Msk            (1UL << 8U)

// --- ADC_CR2 ---
#define ADC_CR2_ADON_Msk            (1UL << 0U)
#define ADC_CR2_CONT_Msk            (1UL << 1U)
#define ADC_CR2_CAL_Msk             (1UL << 2U)
#define ADC_CR2_RSTCAL_Msk          (1UL << 3U)
#define ADC_CR2_DMA_Msk             (1UL << 8U)
#define ADC_CR2_EXTSEL_Pos          17U
#define ADC_CR2_EXTSEL_Msk          (0x7UL << ADC_CR2_EXTSEL_Pos)
#define ADC_CR2_EXTTRIG_Msk         (1UL << 20U)
#define ADC_CR2_SWSTART_Msk         (1UL << 22U)
#define ADC_CR2_TSVREFE_Msk         (1UL << 23U)

// --- ADC_SQR1 ---
#define ADC_SQR1_L_Pos              20U
#define ADC_SQR1_L_Msk              (0xFUL << ADC_SQR1_L_Pos)

typedef enum
{
    TIM1_CH1 = 0x0U,
    TIM1_CH2 = 0x1U,
    TIM1_CH3 = 0x2U,
    TIM2_CH2 = 0x3U,
    TIM3_TRGO = 0x4U,
    TIM4_CH4 = 0x5U,
    EXTI_LINE11 = 0x6U,
    SWSTART = 0x7U,
} ADC_EXTSEL;

typedef enum {
    ADC_SMP_1_5_CYC   = 0x0U,
    ADC_SMP_7_5_CYC   = 0x1U,
    ADC_SMP_13_5_CYC  = 0x2U,
    ADC_SMP_28_5_CYC  = 0x3U,
    ADC_SMP_41_5_CYC  = 0x4U,
    ADC_SMP_55_5_CYC  = 0x5U,
    ADC_SMP_71_5_CYC  = 0x6U,
    ADC_SMP_239_5_CYC = 0x7U
} ADC_SampleTime;

void adc_initSingle(ADC_TypeDef *ADCx, ADC_EXTSEL extsel);
void adc_setSampleTime(ADC_TypeDef *ADCx, uint8_t channel, ADC_SampleTime smp);
uint16_t adc_readChannel(ADC_TypeDef *ADCx, uint8_t channel);

#endif // STM32_BAREMETAL_ADC_H