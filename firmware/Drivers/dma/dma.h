#ifndef STM32_BAREMETAL_DMA_H
#define STM32_BAREMETAL_DMA_H

#include <stdint.h>
#include "stm32f10x.h"

// --- DMA_CCR ---
#define DMA_CCR_EN_Msk              (1UL << 0U)
#define DMA_CCR_TCIE_Msk            (1UL << 1U)
#define DMA_CCR_HTIE_Msk            (1UL << 2U)
#define DMA_CCR_TEIE_Msk            (1UL << 3U)
#define DMA_CCR_DIR_Msk             (1UL << 4U)     // 0: Periph->Mem, 1: Mem->Periph
#define DMA_CCR_CIRC_Msk            (1UL << 5U)
#define DMA_CCR_PINC_Msk            (1UL << 6U)
#define DMA_CCR_MINC_Msk            (1UL << 7U)

#define DMA_CCR_PSIZE_Pos           8U
#define DMA_CCR_PSIZE_Msk           (0x3UL << DMA_CCR_PSIZE_Pos)
#define DMA_CCR_MSIZE_Pos           10U
#define DMA_CCR_MSIZE_Msk           (0x3UL << DMA_CCR_MSIZE_Pos)
#define DMA_CCR_PL_Pos              12U
#define DMA_CCR_PL_Msk              (0x3UL << DMA_CCR_PL_Pos)
#define DMA_CCR_MEM2MEM_Msk         (1UL << 14U)

// --- DMA_ISR / IFCR (ch = 1..7) ---
#define DMA_FLAG_GIF_Msk(CH)        (0x1UL << (((CH) - 1U) * 4U))
#define DMA_FLAG_TCIF_Msk(CH)       (0x2UL << (((CH) - 1U) * 4U))
#define DMA_FLAG_HTIF_Msk(CH)       (0x4UL << (((CH) - 1U) * 4U))
#define DMA_FLAG_TEIF_Msk(CH)       (0x8UL << (((CH) - 1U) * 4U))

typedef enum {
    DMA_DIR_PERIPH_TO_MEM = 0U,
    DMA_DIR_MEM_TO_PERIPH = 1U
} DMA_Dir;

typedef enum {
    DMA_WIDTH_8BIT  = 0x0U,
    DMA_WIDTH_16BIT = 0x1U,
    DMA_WIDTH_32BIT = 0x2U
} DMA_DataWidth;

typedef enum {
    DMA_PRIO_LOW       = 0x0U,
    DMA_PRIO_MEDIUM    = 0x1U,
    DMA_PRIO_HIGH      = 0x2U,
    DMA_PRIO_VERY_HIGH = 0x3U
} DMA_Priority;

typedef struct {
    uint32_t periph_addr;
    uint32_t mem_addr;
    uint16_t count;
    DMA_Dir dir;
    DMA_DataWidth psize;
    DMA_DataWidth msize;
    DMA_Priority priority;
    uint8_t pinc;
    uint8_t minc;
    uint8_t circular;
    uint8_t tc_irq;
    uint8_t ht_irq;
} DMA_Config;

void dma_configChannel(DMA_Channel_TypeDef *CHx, const DMA_Config *cfg);
void dma_start(DMA_Channel_TypeDef *CHx);
void dma_stop(DMA_Channel_TypeDef *CHx);
void dma_clearFlag(DMA_TypeDef *DMAx, uint8_t ch_num, uint32_t flag);

#endif // STM32_BAREMETAL_DMA_H