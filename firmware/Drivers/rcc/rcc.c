#include "rcc.h"

static uint32_t s_sysclk_hz = 8000000U;
static uint32_t s_hclk_hz   = 8000000U;
static uint32_t s_pclk1_hz  = 8000000U;
static uint32_t s_pclk2_hz  = 8000000U;

static volatile uint32_t *getBusEnReg(RCC_Peri peripheral, uint32_t *mask)
{
    switch (peripheral)
    {
        case RCC_Peri_AFIO: *mask = RCC_APB2ENR_AFIOEN_Msk; return &RCC->APB2ENR;
        case RCC_Peri_GPIOA: *mask = RCC_APB2ENR_IOPAEN_Msk; return &RCC->APB2ENR;
        case RCC_Peri_GPIOB: *mask = RCC_APB2ENR_IOPBEN_Msk; return &RCC->APB2ENR;
        case RCC_Peri_GPIOC: *mask = RCC_APB2ENR_IOPCEN_Msk; return &RCC->APB2ENR;
        case RCC_Peri_ADC1: *mask = RCC_APB2ENR_ADC1EN_Msk; return &RCC->APB2ENR;
        case RCC_Peri_ADC2: *mask = RCC_APB2ENR_ADC2EN_Msk; return &RCC->APB2ENR;
        case RCC_Peri_TIM1: *mask = RCC_APB2ENR_TIM1EN_Msk; return &RCC->APB2ENR;
        case RCC_Peri_SPI1: *mask = RCC_APB2ENR_SPI1EN_Msk; return &RCC->APB2ENR;
        case RCC_Peri_USART1: *mask = RCC_APB2ENR_USART1EN_Msk; return &RCC->APB2ENR;
        case RCC_Peri_TIM2: *mask = RCC_APB1ENR_TIM2EN_Msk; return &RCC->APB1ENR;
        case RCC_Peri_SPI2: *mask = RCC_APB1ENR_SPI2EN_Msk; return &RCC->APB1ENR;
        case RCC_Peri_USART2: *mask = RCC_APB1ENR_USART2EN_Msk; return &RCC->APB1ENR;
        case RCC_Peri_I2C1: *mask = RCC_APB1ENR_I2C1EN_Msk; return &RCC->APB1ENR;
        case RCC_Peri_DMA1: *mask = RCC_AHBENR_DMA1EN_Msk; return &RCC->AHBENR;
        case RCC_Peri_DMA2: *mask = RCC_AHBENR_DMA2EN_Msk; return &RCC->AHBENR;
        case RCC_Peri_TIM3: *mask = RCC_APB1ENR_TIM3EN_Msk; return &RCC->APB1ENR;
        case RCC_Peri_TIM4: *mask = RCC_APB1ENR_TIM4EN_Msk; return &RCC->APB1ENR;
        case RCC_Peri_CRC: *mask = RCC_AHBENR_CRCEN_Msk; return &RCC->AHBENR;

        default: *mask = 0UL; return 0;
    }
}

void rcc_periphClockEnable(RCC_Peri periph)
{
    uint32_t mask;
    volatile uint32_t *reg = getBusEnReg(periph, &mask);
    if (reg != 0)
    {
        SET_BIT(*reg, mask);
        (void)READ_BIT(*reg, mask);
    }
}

void rcc_periphClockDisable(RCC_Peri periph)
{
    uint32_t mask;
    volatile uint32_t *reg = getBusEnReg(periph, &mask);
    if (reg != 0)
    {
        CLEAR_BIT(*reg, mask);
    }
}

void rcc_maxSysClk_HSE()
{
    SET_BIT(RCC->CR, RCC_CR_HSEON_Msk);
    while (!READ_BIT(RCC->CR, RCC_CR_HSERDY_Msk));

    MODIFY_REG(FLASH->ACR, FLASH_ACR_LATENCY_Msk, FLASH_ACR_LATENCY_2 | FLASH_ACR_PRFTBE_Msk);

    MODIFY_REG(RCC->CFGR, RCC_CFGR_HPRE_Msk | RCC_CFGR_PPRE1_Msk | RCC_CFGR_PPRE2_Msk | RCC_CFGR_ADCPRE_Msk | RCC_CFGR_PLLSRC_Msk | RCC_CFGR_PLLMUL_Msk,
        RCC_CFGR_HPRE_DIV1 | RCC_CFGR_PPRE1_DIV2 | RCC_CFGR_PPRE2_DIV1 | RCC_CFGR_ADCPRE_DIV6 | RCC_CFGR_PLLSRC_HSE | RCC_CFGR_PLLMUL_9);

    SET_BIT(RCC->CR, RCC_CR_PLLON_Msk);
    while (!READ_BIT(RCC->CR, RCC_CR_PLLRDY_Msk));

    MODIFY_REG(RCC->CFGR, RCC_CFGR_SW_Msk, RCC_CFGR_SW_PLL);
    while (READ_BIT(RCC->CFGR, RCC_CFGR_SWS_Msk) != RCC_CFGR_SWS_PLL);

    s_sysclk_hz = 72000000U;
    s_hclk_hz   = 72000000U;
    s_pclk1_hz  = 36000000U;
    s_pclk2_hz  = 72000000U;
}

uint32_t rcc_getSysClkFreq()
{
    return s_sysclk_hz;
}
uint32_t rcc_getHCLKFreq()
{
    return s_hclk_hz;
}
uint32_t rcc_getPCLK1Freq()
{
    return s_pclk1_hz;
}
uint32_t rcc_getPCLK2Freq()
{
    return s_pclk2_hz;
}