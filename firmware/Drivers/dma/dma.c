#include "dma.h"

void dma_configChannel(DMA_Channel_TypeDef *CHx, const DMA_Config *cfg)
{
    CLEAR_BIT(CHx->CCR, DMA_CCR_EN_Msk);

    WRITE_REG(CHx->CPAR, cfg->periph_addr);
    WRITE_REG(CHx->CMAR, cfg->mem_addr);
    WRITE_REG(CHx->CNDTR, (uint32_t)cfg->count);

    uint32_t ccr = ((uint32_t)cfg->psize << DMA_CCR_PSIZE_Pos) |
                   ((uint32_t)cfg->msize << DMA_CCR_MSIZE_Pos) |
                   ((uint32_t)cfg->priority << DMA_CCR_PL_Pos);

    if (cfg->dir == DMA_DIR_MEM_TO_PERIPH) ccr |= DMA_CCR_DIR_Msk;
    if (cfg->pinc)                         ccr |= DMA_CCR_PINC_Msk;
    if (cfg->minc)                         ccr |= DMA_CCR_MINC_Msk;
    if (cfg->circular)                     ccr |= DMA_CCR_CIRC_Msk;
    if (cfg->tc_irq)                       ccr |= DMA_CCR_TCIE_Msk;
    if (cfg->ht_irq)                       ccr |= DMA_CCR_HTIE_Msk;

    WRITE_REG(CHx->CCR, ccr);
}

void dma_start(DMA_Channel_TypeDef *CHx)
{
    SET_BIT(CHx->CCR, DMA_CCR_EN_Msk);
}

void dma_stop(DMA_Channel_TypeDef *CHx)
{
    CLEAR_BIT(CHx->CCR, DMA_CCR_EN_Msk);
}

void dma_clearFlag(DMA_TypeDef *DMAx, uint8_t ch_num, uint32_t flag)
{
    if (ch_num < 1U || ch_num > 7U) return;
    WRITE_REG(DMAx->IFCR, flag);
}