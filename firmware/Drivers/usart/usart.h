#ifndef STM32_BAREMETAL_USART_H
#define STM32_BAREMETAL_USART_H

#include <stdint.h>
#include "stm32f10x.h"

// --- USART_SR ---
#define USART_SR_ORE_Msk            (1UL << 3U)
#define USART_SR_IDLE_Msk           (1UL << 4U)
#define USART_SR_RXNE_Msk           (1UL << 5U)
#define USART_SR_TC_Msk             (1UL << 6U)
#define USART_SR_TXE_Msk            (1UL << 7U)

// --- USART_CR1 ---
#define USART_CR1_RE_Msk            (1UL << 2U)
#define USART_CR1_TE_Msk            (1UL << 3U)
#define USART_CR1_IDLEIE_Msk        (1UL << 4U)
#define USART_CR1_RXNEIE_Msk        (1UL << 5U)
#define USART_CR1_TCIE_Msk          (1UL << 6U)
#define USART_CR1_TXEIE_Msk         (1UL << 7U)
#define USART_CR1_PCE_Msk           (1UL << 10U)
#define USART_CR1_M_Msk             (1UL << 12U)
#define USART_CR1_UE_Msk            (1UL << 13U)

// --- USART_CR2 ---
#define USART_CR2_STOP_Pos          12U
#define USART_CR2_STOP_Msk          (0x3UL << USART_CR2_STOP_Pos)
#define USART_CR2_STOP_1BIT         (0x0UL << USART_CR2_STOP_Pos)
#define USART_CR2_STOP_2BIT         (0x2UL << USART_CR2_STOP_Pos)

// --- USART_CR3 ---
#define USART_CR3_DMAR_Msk          (1UL << 6U)
#define USART_CR3_DMAT_Msk          (1UL << 7U)

void usart_init(USART_TypeDef *USARTx, uint32_t pclk_hz, uint32_t baudrate);
void usart_writeByte(USART_TypeDef *USARTx, uint8_t data);
void usart_writeString(USART_TypeDef *USARTx, const char *str);
uint8_t usart_readByte(USART_TypeDef *USARTx);
void usart_enableRxInterrupt(USART_TypeDef *USARTx);
void usart_enableDMA(USART_TypeDef *USARTx, uint8_t tx_en, uint8_t rx_en);

#endif // STM32_BAREMETAL_USART_H