#ifndef STM32_BAREMETAL_TIM_H
#define STM32_BAREMETAL_TIM_H

#include <stdint.h>
#include "stm32f10x.h"

// --- TIM_CR1 ---
#define TIM_CR1_CEN_Msk             (1UL << 0U)
#define TIM_CR1_UDIS_Msk            (1UL << 1U)
#define TIM_CR1_URS_Msk             (1UL << 2U)
#define TIM_CR1_OPM_Msk             (1UL << 3U)
#define TIM_CR1_DIR_Msk             (1UL << 4U)
#define TIM_CR1_ARPE_Msk            (1UL << 7U)

// --- TIM_CR2 ---
#define TIM_CR2_MMS_Pos             (4U)
#define TIM_CR2_MMS_Msk             (0x7UL << TIM_CR2_MMS_Pos)

// --- TIM_SMCR ---
#define TIM_SMCR_ETF_Pos            (8U)
#define TIM_SMCR_ETF_Msk            (0xFUL << TIM_SMCR_ETF_Pos)
#define TIM_SMCR_ETPS_Pos           (12U)
#define TIM_SMCR_ETPS_Msk           (0x3UL << TIM_SMCR_ETPS_Pos)
#define TIM_SMCR_ECE_Msk            (1UL << 14U)
#define TIM_SMCR_ETP_Msk            (1UL << 15U)

// --- TIM_DIER & SR & EGR ---
#define TIM_DIER_UIE_Msk            (1UL << 0U)
#define TIM_SR_UIF_Msk              (1UL << 0U)
#define TIM_EGR_UG_Msk              (1UL << 0U)

// --- TIM_BDTR (TIM1) ---
#define TIM_BDTR_MOE_Msk            (1UL << 15U)

// --- TIM_SMCR ---
#define TIM_SMCR_SMS_Pos            (0U)
#define TIM_SMCR_SMS_Msk            (0x7UL << TIM_SMCR_SMS_Pos)
#define TIM_SMCR_TS_Pos             (4U)
#define TIM_SMCR_TS_Msk             (0x7UL << TIM_SMCR_TS_Pos)
#define TIM_SMCR_ETF_Pos            (8U)
#define TIM_SMCR_ETF_Msk            (0xFUL << TIM_SMCR_ETF_Pos)
#define TIM_SMCR_ETPS_Pos           (12U)
#define TIM_SMCR_ETPS_Msk           (0x3UL << TIM_SMCR_ETPS_Pos)
#define TIM_SMCR_ECE_Msk            (1UL << 14U)
#define TIM_SMCR_ETP_Msk            (1UL << 15U)

typedef enum {
    TIM_CH_1 = 1U,
    TIM_CH_2 = 2U,
    TIM_CH_3 = 3U,
    TIM_CH_4 = 4U
} TIM_Channel;

typedef enum {
    TIM_TRGO_RESET   = 0x0U,
    TIM_TRGO_ENABLE  = 0x1U,
    TIM_TRGO_UPDATE  = 0x2U,
    TIM_TRGO_OC1     = 0x3U,
    TIM_TRGO_OC1REF  = 0x4U,
    TIM_TRGO_OC2REF  = 0x5U,
    TIM_TRGO_OC3REF  = 0x6U,
    TIM_TRGO_OC4REF  = 0x7U
} TIM_TrgoSource;

typedef enum {
    TIM_PWM_MODE_1 = 0x6U,
    TIM_PWM_MODE_2 = 0x7U
} TIM_PwmMode;

typedef enum {
    TIM_POLARITY_HIGH = 0U,
    TIM_POLARITY_LOW  = 1U
} TIM_Polarity;

typedef enum {
    TIM_ETR_RISING  = 0U,
    TIM_ETR_FALLING = 1U
} TIM_EtrPolarity;

typedef enum {
    TIM_EXT_CLK_MODE_1 = 0U,    // chon nguon qua TS
    TIM_EXT_CLK_MODE_2 = 1U     // Dem luon tu ETR
} TIM_ExtClockMode;

typedef enum {
    TIM_TS_ITR0    = 0x0U,
    TIM_TS_ITR1    = 0x1U,
    TIM_TS_ITR2    = 0x2U,
    TIM_TS_ITR3    = 0x3U,
    TIM_TS_TI1F_ED = 0x4U,      // ca 2 canh cua CH1
    TIM_TS_TI1FP1  = 0x5U,      // chan CH1 da qua loc
    TIM_TS_TI2FP2  = 0x6U,      // chan CH2 da qua loc
    TIM_TS_ETRF    = 0x7U       // chan ETR da qua loc
} TIM_TriggerSource;

typedef enum {
    TIM_ETR_PSC_DIV1 = 0x0U,
    TIM_ETR_PSC_DIV2 = 0x1U,
    TIM_ETR_PSC_DIV4 = 0x2U,
    TIM_ETR_PSC_DIV8 = 0x3U
} TIM_EtrPrescaler;

typedef enum {
    TIM_FILTER_NONE          = 0x0U,
    TIM_FILTER_CK_INT_N2     = 0x1U, // f_SAMPLING = f_CK_INT,  N = 2 su kien
    TIM_FILTER_CK_INT_N4     = 0x2U, // f_SAMPLING = f_CK_INT,  N = 4
    TIM_FILTER_CK_INT_N8     = 0x3U, // f_SAMPLING = f_CK_INT,  N = 8
    TIM_FILTER_DTS_DIV2_N6   = 0x4U, // f_SAMPLING = f_DTS / 2, N = 6
    TIM_FILTER_DTS_DIV2_N8   = 0x5U, // f_SAMPLING = f_DTS / 2, N = 8
    TIM_FILTER_DTS_DIV4_N6   = 0x6U, // f_SAMPLING = f_DTS / 4, N = 6
    TIM_FILTER_DTS_DIV4_N8   = 0x7U, // f_SAMPLING = f_DTS / 4, N = 8
    TIM_FILTER_DTS_DIV8_N6   = 0x8U, // f_SAMPLING = f_DTS / 8, N = 6
    TIM_FILTER_DTS_DIV8_N8   = 0x9U, // f_SAMPLING = f_DTS / 8, N = 8
    TIM_FILTER_DTS_DIV16_N5  = 0xAU, // f_SAMPLING = f_DTS / 16, N = 5
    TIM_FILTER_DTS_DIV16_N6  = 0xBU, // f_SAMPLING = f_DTS / 16, N = 6
    TIM_FILTER_DTS_DIV16_N8  = 0xCU, // f_SAMPLING = f_DTS / 16, N = 8
    TIM_FILTER_DTS_DIV32_N5  = 0xDU, // f_SAMPLING = f_DTS / 32, N = 5
    TIM_FILTER_DTS_DIV32_N6  = 0xEU, // f_SAMPLING = f_DTS / 32, N = 6
    TIM_FILTER_DTS_DIV32_N8  = 0xFU  // f_SAMPLING = f_DTS / 32, N = 8
} TIM_Filter;


typedef struct {
    uint16_t psc;
    uint16_t arr;
    uint8_t  arpe;
} TIM_BaseConfig;

typedef struct {
    TIM_Channel  channel;
    TIM_PwmMode  mode;
    TIM_Polarity polarity;
    uint16_t     compare;
    uint8_t      preload;
} TIM_PwmConfig;

typedef struct {
    TIM_ExtClockMode  mode;
    TIM_TriggerSource source;     // only mode 1
    TIM_EtrPolarity   polarity;   // rising / falling
    TIM_EtrPrescaler  prescaler;
    TIM_Filter        filter;
} TIM_ExtClockConfig;

void tim_initBase(TIM_TypeDef *TIMx, const TIM_BaseConfig *cfg);
void tim_enable(TIM_TypeDef *TIMx);
void tim_disable(TIM_TypeDef *TIMx);

void tim_setCounter(TIM_TypeDef *TIMx, uint16_t cnt);
void tim_setArr(TIM_TypeDef *TIMx, uint16_t arr);
void tim_generateUpdate(TIM_TypeDef *TIMx);
void tim_configTrgo(TIM_TypeDef *TIMx, TIM_TrgoSource src);
void tim_configPwm(TIM_TypeDef *TIMx, const TIM_PwmConfig *cfg);
void tim_setCompare(TIM_TypeDef *TIMx, TIM_Channel ch, uint16_t val);
void tim_configExtClock(TIM_TypeDef *TIMx, const TIM_ExtClockConfig *cfg);
void tim_setMainOutput(TIM_TypeDef *TIMx, uint8_t enable);

#endif // STM32_BAREMETAL_TIM_H