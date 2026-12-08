#include "usart_utils.h"
#include "irq_config.h"
#include "crc.h"
#include "board_init.h"

static RTA_Frame   s_tx_frames[2];
static uint8_t     s_tx_buf_idx = 0U;
static uint16_t    s_seq_id     = 0U;

void usart1_sendFrame(const RTA_Frame *frame)
{
    if (READ_BIT(DMA1_Channel(4)->CCR, DMA_CCR_EN_Msk)) {
        while (!READ_BIT(DMA1->ISR, DMA_FLAG_TCIF_Msk(4U)));
        dma_clearFlag(DMA1, 4U, DMA_FLAG_TCIF_Msk(4U));
    }

    WRITE_REG(USART1->SR, ~USART_SR_TC_Msk);

    DMA_Config tx_dma = {
        .periph_addr = (uint32_t)&USART1->DR,
        .mem_addr    = (uint32_t)frame,
        .count       = sizeof(RTA_Frame),
        .dir         = DMA_DIR_MEM_TO_PERIPH,
        .psize       = DMA_WIDTH_8BIT,
        .msize       = DMA_WIDTH_8BIT,
        .priority    = DMA_PRIO_HIGH,
        .pinc        = 0U,
        .minc        = 1U,
        .circular    = 0U,
        .tc_irq      = 0U
    };
    dma_configChannel(DMA1_Channel(4), &tx_dma);
    dma_start(DMA1_Channel(4));
}

void audio_process(void)
{
    int8_t half = g_readyHalf_idx;
    if (half < 0) return;
    g_readyHalf_idx = -1;

    const volatile uint16_t *src = g_adc_buf + (uint32_t)half*AUDIO_HALF_BUF_LEN;
    RTA_Frame *frm = &s_tx_frames[s_tx_buf_idx];

    rta_pack12BitSamples(src, frm->packed_samples, AUDIO_HALF_BUF_LEN);

    frm->sync            = RTA_SYNC_WORD;
    frm->seq_id          = s_seq_id++;
    frm->sample_count    = AUDIO_HALF_BUF_LEN;
    frm->fs_hz           = (uint16_t)app_getCurrentFs();
    frm->status_flag     = app_getStatusFlags();
    frm->dmaOverrun_cnt = g_dmaOverrun_cnt;
    frm->uptime_ms       = systick_getTick();
    frm->crc32           = crc_calculateWords((const uint32_t *)frm, (sizeof(RTA_Frame) - 4U) / 4U);

    usart1_sendFrame(frm);
    s_tx_buf_idx ^= 1U;
}