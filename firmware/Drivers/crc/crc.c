#include "crc.h"

void crc_reset(void)
{
    SET_BIT(CRC->CR, CRC_CR_RESET_Msk);
    while (READ_BIT(CRC->CR, CRC_CR_RESET_Msk));
}

uint32_t crc_calculateWords(const uint32_t *words, uint32_t word_count)
{
    crc_reset();
    for (uint32_t i = 0; i < word_count; i++) {
        WRITE_REG(CRC->DR, words[i]);
    }
    return CRC->DR;
}