#include "adc.h"

void adc_initSingle(ADC_TypeDef *ADCx, ADC_EXTSEL extsel)
{
    MODIFY_REG(ADCx->CR2, ADC_CR2_EXTSEL_Msk | ADC_CR2_CONT_Msk,
               extsel << ADC_CR2_EXTSEL_Pos | ADC_CR2_EXTTRIG_Msk);

    SET_BIT(ADCx->CR2, ADC_CR2_ADON_Msk);
    for (volatile uint32_t i = 0; i < 1000U; i++);

    SET_BIT(ADCx->CR2, ADC_CR2_RSTCAL_Msk);
    while (READ_BIT(ADCx->CR2, ADC_CR2_RSTCAL_Msk));

    SET_BIT(ADCx->CR2, ADC_CR2_CAL_Msk);
    while (READ_BIT(ADCx->CR2, ADC_CR2_CAL_Msk));
}

void adc_setSampleTime(ADC_TypeDef *ADCx, uint8_t channel, ADC_SampleTime smp)
{
    if (channel <= 9U) {
        uint32_t shift = channel * 3U;
        MODIFY_REG(ADCx->SMPR2, (0x7UL << shift), ((uint32_t)smp << shift));
    }
    else if (channel <= 17U) {
        uint32_t shift = (channel - 10U) * 3U;
        MODIFY_REG(ADCx->SMPR1, (0x7UL << shift), ((uint32_t)smp << shift));
    }
}

uint16_t adc_readChannel(ADC_TypeDef *ADCx, uint8_t channel)
{
    if (channel > 17U) return 0U;

    MODIFY_REG(ADCx->SQR1, ADC_SQR1_L_Msk, 0UL);
    MODIFY_REG(ADCx->SQR3, 0x1FUL, (uint32_t)channel);

    SET_BIT(ADCx->CR2, ADC_CR2_SWSTART_Msk);
    while (!READ_BIT(ADCx->SR, ADC_SR_EOC_Msk));

    return (uint16_t)(ADCx->DR & 0x0FFFUL);
}