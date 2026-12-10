#ifndef STM32_BAREMETAL_I2S_PLAYER_H
#define STM32_BAREMETAL_I2S_PLAYER_H

#include <stdint.h>

void i2s_player_init(void);
void i2s_player_task(void);
uint8_t i2s_player_isPlaying(void);

#endif /* STM32_BAREMETAL_I2S_PLAYER_H */