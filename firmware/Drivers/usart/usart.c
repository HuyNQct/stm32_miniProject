#include "usart.h"

void usart_init(USART_TypeDef *USARTx, uint32_t pclk_hz, uint32_t baudrate)
{
    CLEAR_BIT(USARTx->CR1, USART_CR1_UE_Msk);

    // STM32F1 oversampling 16x: BRR = round(pclk / baud)
    WRITE_REG(USARTx->BRR, (pclk_hz + (baudrate / 2U)) / baudrate);

    // Cấu hình mặc định 8-N-1, bật TX + RX
    MODIFY_REG(USARTx->CR2, USART_CR2_STOP_Msk, USART_CR2_STOP_1BIT);
    WRITE_REG(USARTx->CR1, USART_CR1_TE_Msk | USART_CR1_RE_Msk | USART_CR1_UE_Msk);
}

void usart_writeByte(USART_TypeDef *USARTx, uint8_t data)
{
    while (!READ_BIT(USARTx->SR, USART_SR_TXE_Msk));
    WRITE_REG(USARTx->DR, (uint32_t)data);
}

void usart_writeString(USART_TypeDef *USARTx, const char *str)
{
    while (*str) {
        usart_writeByte(USARTx, (uint8_t)(*str++));
    }
    while (!READ_BIT(USARTx->SR, USART_SR_TC_Msk));
}

uint8_t usart_readByte(USART_TypeDef *USARTx)
{
    while (!READ_BIT(USARTx->SR, USART_SR_RXNE_Msk));
    return (uint8_t)(USARTx->DR & 0xFFUL);
}

void usart_enableRxInterrupt(USART_TypeDef *USARTx)
{
    SET_BIT(USARTx->CR1, USART_CR1_RXNEIE_Msk);
}

void usart_enableDMA(USART_TypeDef *USARTx, uint8_t tx_en, uint8_t rx_en)
{
    if (tx_en) SET_BIT(USARTx->CR3, USART_CR3_DMAT_Msk);
    else       CLEAR_BIT(USARTx->CR3, USART_CR3_DMAT_Msk);

    if (rx_en) SET_BIT(USARTx->CR3, USART_CR3_DMAR_Msk);
    else       CLEAR_BIT(USARTx->CR3, USART_CR3_DMAR_Msk);
}