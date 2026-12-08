#ifndef STM32_BAREMETAL_USART_UTILS_H
#define STM32_BAREMETAL_USART_UTILS_H

#include "stm32f10x.h"
#include "usart.h"
#include "dma.h"
#include "systick.h"
#include "rta_protocol.h"
#include "irq_config.h"

void usart1_sendFrame(const RTA_Frame *frame);
void audio_process(void);

#endif //STM32_BAREMETAL_USART_UTILS_H
