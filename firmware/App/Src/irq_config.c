#include "irq_config.h"

#define BTN_DEBOUNCE_MS         30U
#define USART_CR1_PS_Msk        (1UL << 9U)
#define USART_SR_PE_Msk         (1UL << 0U)
#define USART_SR_FE_Msk         (1UL << 1U)
#define USART_SR_NE_Msk         (1UL << 2U)
#define TIM_CR1_CEN_Msk         (1UL << 0U)

volatile int8_t g_readyHalf_idx = -1;  // -1 = chua co, 0 = fisrt half, 1 = second half
volatile uint16_t g_dmaOverrun_cnt = 0U;

void DMA1_Channel1_IRQHandler(void)
{
    uint32_t isr = DMA1->ISR;

    if (isr & DMA_FLAG_HTIF_Msk(1U)) {
        dma_clearFlag(DMA1, 1U, DMA_FLAG_HTIF_Msk(1U));
        if (g_readyHalf_idx != -1) {
            g_dmaOverrun_cnt++;
        }
        g_readyHalf_idx = 0;
    }

    if (isr & DMA_FLAG_TCIF_Msk(1U)) {
        dma_clearFlag(DMA1, 1U, DMA_FLAG_TCIF_Msk(1U));
        if (g_readyHalf_idx != -1) {
            g_dmaOverrun_cnt++;
        }
        g_readyHalf_idx = 1;
    }
}

static volatile uint16_t s_status_flags = RTA_FLAG_STREAM_EN;
static volatile uint16_t s_current_fs   = (uint16_t)AUDIO_SAMPLE_RATE;
static volatile uint8_t  s_btn_pressed  = 0U;
static volatile uint32_t s_last_btn_ms  = 0U;

uint16_t app_getStatusFlags(void)
{
    return s_status_flags;
}

uint16_t app_getCurrentFs(void)
{
    return s_current_fs;
}

static void toggle_stream_state(void)
{
    s_status_flags ^= RTA_FLAG_STREAM_EN;
    if (s_status_flags & RTA_FLAG_STREAM_EN) {
        SET_BIT(TIM3->CR1, TIM_CR1_CEN_Msk);
    } else {
        CLEAR_BIT(TIM3->CR1, TIM_CR1_CEN_Msk);
    }
}

static void toggle_parity_error_inject(void)
{
    s_status_flags ^= RTA_FLAG_PARITY_ERR;
    if (s_status_flags & RTA_FLAG_PARITY_ERR) {
        SET_BIT(USART1->CR1, USART_CR1_PS_Msk);   // Đổi sang Odd Parity -> tạo lỗi trên PC
    } else {
        CLEAR_BIT(USART1->CR1, USART_CR1_PS_Msk); // Trả về Even Parity chuẩn
    }
}

static void set_sampling_rate(uint32_t fs_hz)
{
    uint32_t pclk1 = rcc_getPCLK1Freq();
    uint32_t tim3_clk = (pclk1 < rcc_getHCLKFreq()) ? (pclk1 * 2U) : pclk1;

    CLEAR_BIT(TIM3->CR1, TIM_CR1_CEN_Msk);
    WRITE_REG(TIM3->CNT, 0U);
    WRITE_REG(TIM3->ARR, (tim3_clk / fs_hz) - 1U);
    s_current_fs = (uint16_t)fs_hz;

    if (s_status_flags & RTA_FLAG_STREAM_EN) {
        SET_BIT(TIM3->CR1, TIM_CR1_CEN_Msk);
    }
}

void USART2_IRQHandler(void)
{
    uint32_t sr = USART2->SR;

    if (sr & (USART_SR_RXNE_Msk | USART_SR_ORE_Msk | USART_SR_FE_Msk | USART_SR_NE_Msk | USART_SR_PE_Msk)) {
        uint8_t cmd = (uint8_t)(USART2->DR & 0xFFUL);
        if ((sr & (USART_SR_RXNE_Msk | USART_SR_FE_Msk | USART_SR_ORE_Msk)) == USART_SR_RXNE_Msk) {
            switch (cmd) {
                case 'S':
                    toggle_stream_state();
                    break;
                case 'E':
                    toggle_parity_error_inject();
                    break;
                case '1':
                    set_sampling_rate(10000UL);
                    break;
                case '2':
                    set_sampling_rate(20000UL);
                    break;
                case '4':
                    set_sampling_rate(40000UL);
                    break;
                default:
                    break;
            }
        }
    }
}

void EXTI0_IRQHandler(void)
{
    if (exti_isPending(BTN_EXTI_LINE)) {
        exti_clearPending(BTN_EXTI_LINE);

        uint32_t now = systick_getTick();
        if ((now - s_last_btn_ms) >= BTN_DEBOUNCE_MS) {
            s_last_btn_ms = now;
            s_btn_pressed = 1U;
        }
    }
}

void app_processButtonEvent(void)
{
    if (s_btn_pressed) {
        s_btn_pressed = 0U;
        toggle_stream_state();
    }
}
