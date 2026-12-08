#include "rta_protocol.h"

void rta_pack12BitSamples(const volatile uint16_t *src, uint8_t *dst, uint16_t sample_count)
{
    uint16_t s_idx = 0U;
    uint16_t d_idx = 0U;

    while (s_idx < sample_count) {
        uint16_t s0 = src[s_idx]      & 0x0FFFU;
        uint16_t s1 = src[s_idx + 1U] & 0x0FFFU;

        dst[d_idx]      = (uint8_t)(s0 & 0xFFU);
        dst[d_idx + 1U] = (uint8_t)(((s0 >> 8U) & 0x0FU) | ((s1 & 0x0FU) << 4U));
        dst[d_idx + 2U] = (uint8_t)((s1 >> 4U) & 0xFFU);

        s_idx += 2U;
        d_idx += 3U;
    }
}