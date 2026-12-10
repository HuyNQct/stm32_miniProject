#include "i2s_player.h"
#include "stm32f10x.h"
#include "rcc.h"
#include "gpio.h"
#include "dma.h"
#include "spi.h"
#include "tim.h"
#include "nvic.h"
#include "systick.h"
#include "irq_config.h"
#include <stdint.h>

#define RX_PCM_BUF_SIZE     4096U
#define I2S_HALF_FRAMES     256U
#define I2S_FULL_FRAMES     (I2S_HALF_FRAMES * 4U)
#define PLAY_IDLE_TIMEOUT   150U

static volatile uint8_t  s_rx_pcm_buf[RX_PCM_BUF_SIZE];
static uint16_t          s_rx_rd_idx = 0U;

static uint16_t          s_i2s_buf[I2S_FULL_FRAMES];
static volatile int8_t   s_i2s_need_half = -1;
static uint8_t           s_is_playing    = 0U;
static uint32_t          s_last_rx_ms    = 0U;
static uint8_t           s_magic_state   = 0U;

static uint16_t rx_getWriteIdx(void)
{
    return (uint16_t)(RX_PCM_BUF_SIZE - DMA1_Channel(5)->CNDTR) % RX_PCM_BUF_SIZE;
}

static uint16_t rx_available(void)
{
    uint16_t wr = rx_getWriteIdx();
    return (uint16_t)((wr - s_rx_rd_idx) & (RX_PCM_BUF_SIZE - 1U));
}

static uint8_t rx_popByte(void)
{
    uint8_t b = s_rx_pcm_buf[s_rx_rd_idx];
    s_rx_rd_idx = (uint16_t)((s_rx_rd_idx + 1U) & (RX_PCM_BUF_SIZE - 1U));
    return b;
}

static void fill_i2s_half(uint8_t half_idx)
{
    uint16_t *dst = &s_i2s_buf[(uint32_t)half_idx * (I2S_HALF_FRAMES * 2U)];
    uint16_t avail_samples = rx_available() / 2U;

    if (avail_samples > 0U) {
        s_last_rx_ms = systick_getTick();
    }

    for (uint16_t i = 0U; i < I2S_HALF_FRAMES; i++) {
        uint16_t word = 0U;
        if (i < avail_samples) {
            uint16_t lo = rx_popByte();
            uint16_t hi = rx_popByte();
            int16_t sample = (int16_t)(lo | (hi << 8U));
            word = (uint16_t)(sample >> 1); // Bù trễ 1 BCLK chuẩn Philips I2S
        }
        dst[i * 2U]      = word; // Left
        dst[i * 2U + 1U] = word; // Right
    }
}

static void i2s_hardware_start(void)
{
    tim_disable(TIM3);

    for (uint16_t i = 0U; i < I2S_FULL_FRAMES; i++) {
        s_i2s_buf[i] = 0U;
    }
    s_i2s_need_half = -1;

    TIM_BaseConfig tim1_base = {
        .psc  = 0U,
        .arr  = 31U,
        .arpe = 1U
    };
    tim_initBase(TIM1, &tim1_base);

    TIM_PwmConfig tim1_pwm = {
        .channel  = TIM_CH_1,
        .mode     = TIM_PWM_MODE_2,
        .polarity = TIM_POLARITY_HIGH,
        .compare  = 16U,
        .preload  = 1U
    };
    tim_configPwm(TIM1, &tim1_pwm);

    TIM_ExtClockConfig tim1_ext_clk = {
        .mode      = TIM_EXT_CLK_MODE_2,
        .source    = TIM_TS_ETRF,
        .polarity  = TIM_ETR_FALLING,
        .prescaler = TIM_ETR_PSC_DIV1,
        .filter    = TIM_FILTER_NONE
    };
    tim_configExtClock(TIM1, &tim1_ext_clk);

    tim_generateUpdate(TIM1);
    tim_setCounter(TIM1, 31U);
    tim_setMainOutput(TIM1, 1U);
    tim_enable(TIM1);

    SPI_Config spi1_cfg = {
        .role      = SPI_ROLE_MASTER,
        .mode      = SPI_MODE_0,
        .baud_div  = SPI_BR_DIV64,
        .data_size = SPI_DATASIZE_16BIT,
        .bit_order = SPI_BITORDER_MSB_FIRST,
        .direction = SPI_DIR_1LINE_TX,
        .nss       = SPI_NSS_SOFT
    };
    spi_init(SPI1, &spi1_cfg);
    spi_disable(SPI1);

    DMA_Config spi_dma = {
        .periph_addr = (uint32_t)&SPI1->DR,
        .mem_addr    = (uint32_t)s_i2s_buf,
        .count       = I2S_FULL_FRAMES,
        .dir         = DMA_DIR_MEM_TO_PERIPH,
        .psize       = DMA_WIDTH_16BIT,
        .msize       = DMA_WIDTH_16BIT,
        .priority    = DMA_PRIO_HIGH,
        .pinc        = 0U,
        .minc        = 1U,
        .circular    = 1U,
        .tc_irq      = 1U,
        .ht_irq      = 1U
    };
    dma_configChannel(DMA1_Channel(3), &spi_dma);
    dma_start(DMA1_Channel(3));

    spi_enableDMA(SPI1, 1U, 0U);
    spi_enable(SPI1);

    s_is_playing = 1U;
    s_last_rx_ms = systick_getTick();
}

static void i2s_hardware_stop(void)
{
    spi_enableDMA(SPI1, 0U, 0U);
    CLEAR_BIT(DMA1_Channel(3)->CCR, DMA_CCR_EN_Msk);
    spi_disable(SPI1);

    tim_disable(TIM1);
    tim_setMainOutput(TIM1, 0U);

    s_is_playing = 0U;
    s_magic_state = 0U;

    if (app_getStatusFlags() & RTA_FLAG_STREAM_EN) {
        tim_enable(TIM3);
    }
}

void DMA1_Channel3_IRQHandler(void)
{
    uint32_t isr = DMA1->ISR;
    if (isr & DMA_FLAG_HTIF_Msk(3U)) {
        dma_clearFlag(DMA1, 3U, DMA_FLAG_HTIF_Msk(3U));
        s_i2s_need_half = 0;
    }
    if (isr & DMA_FLAG_TCIF_Msk(3U)) {
        dma_clearFlag(DMA1, 3U, DMA_FLAG_TCIF_Msk(3U));
        s_i2s_need_half = 1;
    }
}

void i2s_player_init(void)
{
    gpio_setOutput(GPIOA, 5U, GPIO_MODE_OUT_50MHZ, GPIO_CNF_OUTPUT_ALT_PP);
    gpio_setOutput(GPIOA, 7U, GPIO_MODE_OUT_50MHZ, GPIO_CNF_OUTPUT_ALT_PP);
    gpio_setOutput(GPIOA, 8U, GPIO_MODE_OUT_50MHZ, GPIO_CNF_OUTPUT_ALT_PP);
    gpio_setInput(GPIOA, 12U, GPIO_CNF_INPUT_FLOATING);

    gpio_setInput(GPIOA, 10U, GPIO_CNF_INPUT_PULLUP_DOWN);
    WRITE_REG(GPIOA->BSRR, (1UL << 10U));

    DMA_Config rx_dma = {
        .periph_addr = (uint32_t)&USART1->DR,
        .mem_addr    = (uint32_t)s_rx_pcm_buf,
        .count       = RX_PCM_BUF_SIZE,
        .dir         = DMA_DIR_PERIPH_TO_MEM,
        .psize       = DMA_WIDTH_8BIT,
        .msize       = DMA_WIDTH_8BIT,
        .priority    = DMA_PRIO_VERY_HIGH,
        .pinc        = 0U,
        .minc        = 1U,
        .circular    = 1U,
        .tc_irq      = 0U,
        .ht_irq      = 0U
    };
    dma_configChannel(DMA1_Channel(5), &rx_dma);
    dma_start(DMA1_Channel(5));

    nvic_clearPendingIRQ(DMA1_Channel3_IRQn);
    nvic_enableIRQ(DMA1_Channel3_IRQn);
}

uint8_t i2s_player_isPlaying(void)
{
    return s_is_playing;
}

void i2s_player_task(void)
{
    if (!s_is_playing) {
        static const uint8_t magic[4] = {'P', 'L', 'A', 'Y'};
        while (rx_available() > 0U) {
            uint8_t b = rx_popByte();
            if (b == magic[s_magic_state]) {
                s_magic_state++;
                if (s_magic_state == 4U) {
                    s_magic_state = 0U;
                    i2s_hardware_start();
                    break;
                }
            }
            else {
                s_magic_state = (b == magic[0]) ? 1U : 0U;
                if (s_magic_state == 0U) {
                    app_handleCommand(b);
                }
            }
        }
        return;
    }

    int8_t half = s_i2s_need_half;
    if (half >= 0) {
        s_i2s_need_half = -1;
        fill_i2s_half((uint8_t)half);
    }

    if (rx_available() < 2U && (systick_getTick() - s_last_rx_ms) >= PLAY_IDLE_TIMEOUT) {
        i2s_hardware_stop();
    }
}