#include "board_init.h"
#include "rcc.h"
#include "gpio.h"
#include "systick.h"
#include "nvic.h"
#include "exti.h"
#include "usart.h"
#include "dma.h"
#include "adc.h"
#include "tim.h"
#include "spi.h"

volatile uint16_t g_adc_buf[AUDIO_FULL_BUF_LEN];

static void clocks_setup(void)
{
    rcc_maxSysClk_HSE();    // AHB: 72MHz, APB2: 72Mhz, APB1: 36MHz

    rcc_periphClockEnable(RCC_Peri_AFIO);
    rcc_periphClockEnable(RCC_Peri_GPIOA);
    rcc_periphClockEnable(RCC_Peri_GPIOB);
    rcc_periphClockEnable(RCC_Peri_GPIOC);

    rcc_periphClockEnable(RCC_Peri_DMA1);
    rcc_periphClockEnable(RCC_Peri_ADC1);
    rcc_periphClockEnable(RCC_Peri_TIM3);

    rcc_periphClockEnable(RCC_Peri_USART1); // TX - PA9
    rcc_periphClockEnable(RCC_Peri_USART2); // RX - PA3

    rcc_periphClockEnable(RCC_Peri_CRC);
}

static void gpio_setup(void)
{
    // Micro, analog in
    gpio_setInput(MIC_GPIO_PORT, MIC_GPIO_PIN, GPIO_CNF_INPUT_ANALOG);

    // Led, pp out 2MHz
    gpio_setOutput(LED_GPIO_PORT, LED_GPIO_PIN, GPIO_MODE_OUT_2MHZ, GPIO_CNF_OUTPUT_PP);
    WRITE_REG(LED_GPIO_PORT->BSRR, 1UL << (LED_GPIO_PIN + 16U));

    // USART1 TX, PA9, alt pp out 50MHz
    gpio_setOutput(GPIOA, 9U, GPIO_MODE_OUT_50MHZ, GPIO_CNF_OUTPUT_ALT_PP);

    // USART2 RX, PA3, float in
    gpio_setInput(GPIOA, 3U, GPIO_CNF_INPUT_FLOATING);

    // Button pu/pd in
    gpio_setInput(BTN_GPIO_PORT, BTN_GPIO_PIN, GPIO_CNF_INPUT_PULLUP_DOWN);
    WRITE_REG(BTN_GPIO_PORT->BSRR, 1UL << BTN_GPIO_PIN);
}

static void usartBaud_setup(void)
{
    // init TX: 9-bit + even parity
    usart_init(USART1, rcc_getPCLK2Freq(), USART_TX_BAUDRATE);
    SET_BIT(USART1->CR1, USART_CR1_M_Msk | USART_CR1_PCE_Msk);

    usart_enableDMA(USART1, 1, 0);  // enable tx dma at DMA1_Channel 4

    // init RX + interupt
    usart_init(USART2, rcc_getPCLK1Freq(), USART_RX_BAUDRATE);
    usart_enableRxInterrupt(USART2);
}

static void audio_setup(void)
{
    DMA_Config adc_dma = {
        .periph_addr = (uint32_t)&MIC_ADC->DR,
        .mem_addr = (uint32_t)g_adc_buf,
        .count = AUDIO_FULL_BUF_LEN,
        .dir = DMA_DIR_PERIPH_TO_MEM,
        .psize = DMA_WIDTH_16BIT,
        .msize = DMA_WIDTH_16BIT,
        .priority = DMA_PRIO_VERY_HIGH,
        .pinc = 0U,
        .minc = 1U,
        .circular = 1U,
        .tc_irq = 1U,
        .ht_irq = 1U,
    };
    dma_configChannel(MIC_DMA_CHANNEL, &adc_dma);
    dma_start(MIC_DMA_CHANNEL);

    adc_initSingle(MIC_ADC, TIM3_TRGO);
    adc_setSampleTime(MIC_ADC, MIC_ADC_CHANNEL, ADC_SMP_28_5_CYC);
    MODIFY_REG(MIC_ADC->SQR1, ADC_SQR1_L_Msk, 0UL);
    MODIFY_REG(MIC_ADC->SQR3, GEN_MASK(5, 0), MIC_ADC_CHANNEL);
    SET_BIT(MIC_ADC->CR2, ADC_CR2_DMA_Msk);

    uint32_t pclk1 = rcc_getPCLK1Freq();
    uint32_t tim3_clk = (pclk1 < rcc_getHCLKFreq()) ? (pclk1 * 2U) : pclk1;
    tim_initBase(TIM3, &(TIM_BaseConfig){
            .psc = 0U,
            .arr = (tim3_clk / AUDIO_SAMPLE_RATE) - 1U,
            .arpe = 1U });  // enable auto-reload
    tim_configTrgo(TIM3, TIM_TRGO_UPDATE);
    tim_enable(TIM3);
}

static void irq_setup(void)
{
    // btn interrupt, falling
    exti_config(BTN_EXTI_LINE, EXTI_PORT_B, EXTI_TRIG_FALLING);

    nvic_clearPendingIRQ(DMA1_Channel1_IRQn);
    nvic_enableIRQ(DMA1_Channel1_IRQn);

    nvic_clearPendingIRQ(USART2_IRQn);
    nvic_enableIRQ(USART2_IRQn);

    nvic_clearPendingIRQ(EXTI0_IRQn);
    nvic_enableIRQ(EXTI0_IRQn);
}

void board_init(void)
{
    clocks_setup();
    systick_init(rcc_getHCLKFreq());
    gpio_setup();
    usartBaud_setup();
    irq_setup();
    audio_setup();
}