#include "tim.h"

void tim_initBase(TIM_TypeDef *TIMx, const TIM_BaseConfig *cfg)
{
    if (!cfg) return;

    CLEAR_BIT(TIMx->CR1, TIM_CR1_CEN_Msk);
    WRITE_REG(TIMx->PSC, cfg->psc);
    WRITE_REG(TIMx->ARR, cfg->arr);
    WRITE_REG(TIMx->CNT, 0U);

    if (cfg->arpe) SET_BIT(TIMx->CR1, TIM_CR1_ARPE_Msk);
    else           CLEAR_BIT(TIMx->CR1, TIM_CR1_ARPE_Msk);
}

void tim_enable(TIM_TypeDef *TIMx)
{
    SET_BIT(TIMx->CR1, TIM_CR1_CEN_Msk);
}

void tim_disable(TIM_TypeDef *TIMx)
{
    CLEAR_BIT(TIMx->CR1, TIM_CR1_CEN_Msk);
}

void tim_setCounter(TIM_TypeDef *TIMx, uint16_t cnt)
{
    WRITE_REG(TIMx->CNT, cnt);
}

void tim_setArr(TIM_TypeDef *TIMx, uint16_t arr)
{
    WRITE_REG(TIMx->ARR, arr);
}

void tim_generateUpdate(TIM_TypeDef *TIMx)
{
    WRITE_REG(TIMx->EGR, TIM_EGR_UG_Msk);
}

void tim_configTrgo(TIM_TypeDef *TIMx, TIM_TrgoSource src)
{
    MODIFY_REG(TIMx->CR2, TIM_CR2_MMS_Msk, ((uint32_t)src << TIM_CR2_MMS_Pos));
}

void tim_setCompare(TIM_TypeDef *TIMx, TIM_Channel ch, uint16_t val)
{
    switch (ch) {
        case TIM_CH_1: WRITE_REG(TIMx->CCR1, val); break;
        case TIM_CH_2: WRITE_REG(TIMx->CCR2, val); break;
        case TIM_CH_3: WRITE_REG(TIMx->CCR3, val); break;
        case TIM_CH_4: WRITE_REG(TIMx->CCR4, val); break;
        default: break;
    }
}

void tim_configPwm(TIM_TypeDef *TIMx, const TIM_PwmConfig *cfg)
{
    if (!cfg || cfg->channel < TIM_CH_1 || cfg->channel > TIM_CH_4) return;

    uint32_t ccmr_shift = ((cfg->channel == TIM_CH_2) || (cfg->channel == TIM_CH_4)) ? 8U : 0U;
    uint32_t ccmr_mask  = (0xFFUL << ccmr_shift);
    uint32_t ccmr_val   = (((uint32_t)cfg->mode << 4U) | (cfg->preload ? (1UL << 3U) : 0UL)) << ccmr_shift;

    if (cfg->channel <= TIM_CH_2) MODIFY_REG(TIMx->CCMR1, ccmr_mask, ccmr_val);
    else MODIFY_REG(TIMx->CCMR2, ccmr_mask, ccmr_val);

    tim_setCompare(TIMx, cfg->channel, cfg->compare);

    uint32_t ccer_shift = ((uint32_t)cfg->channel - 1U) * 4U;
    uint32_t ccer_mask  = (0x3UL << ccer_shift);
    uint32_t ccer_val   = ((1UL << 0U) | ((uint32_t)cfg->polarity << 1U)) << ccer_shift;
    MODIFY_REG(TIMx->CCER, ccer_mask, ccer_val);
}

void tim_configExtClock(TIM_TypeDef *TIMx, const TIM_ExtClockConfig *cfg)
{
    if (!cfg) return;

    uint32_t mask = TIM_SMCR_SMS_Msk | TIM_SMCR_TS_Msk | TIM_SMCR_ETF_Msk | TIM_SMCR_ETPS_Msk | TIM_SMCR_ECE_Msk | TIM_SMCR_ETP_Msk;
    uint32_t val = (((uint32_t)cfg->filter    << TIM_SMCR_ETF_Pos)  & TIM_SMCR_ETF_Msk)
                 | (((uint32_t)cfg->prescaler << TIM_SMCR_ETPS_Pos) & TIM_SMCR_ETPS_Msk)
                 | ((cfg->polarity == TIM_ETR_FALLING) ? TIM_SMCR_ETP_Msk : 0UL);

    if (cfg->mode == TIM_EXT_CLK_MODE_2) val |= TIM_SMCR_ECE_Msk;
    else val |= (0x7UL << TIM_SMCR_SMS_Pos) |  (((uint32_t)cfg->source << TIM_SMCR_TS_Pos) & TIM_SMCR_TS_Msk);

    MODIFY_REG(TIMx->SMCR, mask, val);
}

void tim_setMainOutput(TIM_TypeDef *TIMx, uint8_t enable)
{
    if (enable) SET_BIT(TIMx->BDTR, TIM_BDTR_MOE_Msk);
    else        CLEAR_BIT(TIMx->BDTR, TIM_BDTR_MOE_Msk);
}