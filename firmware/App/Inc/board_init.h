#ifndef STM32_BAREMETAL_BOARD_INIT_H
#define STM32_BAREMETAL_BOARD_INIT_H

#include <stdint.h>
#include "board_config.h"

extern volatile uint16_t g_adc_buf[AUDIO_FULL_BUF_LEN];

void board_init(void);

#endif //STM32_BAREMETAL_BOARD_INIT_H
