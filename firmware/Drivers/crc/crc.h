#ifndef STM32_BAREMETAL_CRC_H
#define STM32_BAREMETAL_CRC_H

#include <stdint.h>
#include "stm32f10x.h"

#define CRC_CR_RESET_Msk    (1UL << 0U)

void crc_reset(void);
uint32_t crc_calculateWords(const uint32_t *words, uint32_t word_count);

#endif //STM32_BAREMETAL_CRC_H
