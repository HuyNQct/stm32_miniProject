#ifndef STM32_BAREMETAL_RTA_PROTOCOL_H
#define STM32_BAREMETAL_RTA_PROTOCOL_H

#include <stdint.h>
#include "board_config.h"

#define RTA_FLAG_STREAM_EN      (1U << 0U)
#define RTA_FLAG_PARITY_ERR     (1U << 1U)
#define RTA_SYNC_WORD           0x55AAU

typedef struct __attribute__((packed, aligned(4))) {
    // header
    uint16_t sync;                              // 0x55AA (2B)
    uint16_t seq_id;                            // sequence number (2B)
    uint16_t sample_count;                      // 512 samples (2B)
    uint16_t fs_hz;                             // 40000 Hz (2B)

    uint8_t  packed_samples[AUDIO_PACKED_BYTES]; // 768B (512 samples 12-bit)
    uint16_t  status_flag;                       // current state (2B)
    uint16_t dmaOverrun_cnt;                    // number of DMA overflows (2B)
    uint32_t uptime_ms;                         // systick system runtime (4B)
    uint32_t crc32;
    // total frame = 788B = 197 words
} RTA_Frame;

void rta_pack12BitSamples(const volatile uint16_t *src, uint8_t *dst, uint16_t sample_count);

#endif //STM32_BAREMETAL_RTA_PROTOCOL_H
