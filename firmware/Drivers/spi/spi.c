#include "spi.h"

static void spi_clearOvr(SPI_TypeDef *SPIx)
{
    if (READ_BIT(SPIx->SR, SPI_SR_RXNE_Msk | SPI_SR_OVR_Msk)) {
        volatile uint32_t dummy = SPIx->DR;
        dummy = SPIx->SR;
        (void)dummy;
    }
}

void spi_init(SPI_TypeDef *SPIx, const SPI_Config *cfg)
{
    if (!cfg) return;

    CLEAR_BIT(SPIx->CR1, SPI_CR1_SPE_Msk);

    uint32_t cr1 = 0UL;
    uint32_t cr2 = 0UL;

    if (cfg->role == SPI_ROLE_MASTER) {
        cr1 |= SPI_CR1_MSTR_Msk;
        cr1 |= ((uint32_t)cfg->baud_div << SPI_CR1_BR_Pos) & SPI_CR1_BR_Msk;
    }

    if (cfg->mode == SPI_MODE_1 || cfg->mode == SPI_MODE_3) {
        cr1 |= SPI_CR1_CPHA_Msk;
    }
    if (cfg->mode == SPI_MODE_2 || cfg->mode == SPI_MODE_3) {
        cr1 |= SPI_CR1_CPOL_Msk;
    }

    if (cfg->data_size == SPI_DATASIZE_16BIT) {
        cr1 |= SPI_CR1_DFF_Msk;
    }

    if (cfg->bit_order == SPI_BITORDER_LSB_FIRST) {
        cr1 |= SPI_CR1_LSBFIRST_Msk;
    }

    switch (cfg->direction) {
        case SPI_DIR_2LINES_RXONLY:
            cr1 |= SPI_CR1_RXONLY_Msk;
            break;
        case SPI_DIR_1LINE_TX:
            cr1 |= SPI_CR1_BIDIMODE_Msk | SPI_CR1_BIDIOE_Msk;
            break;
        case SPI_DIR_1LINE_RX:
            cr1 |= SPI_CR1_BIDIMODE_Msk;
            break;
        case SPI_DIR_2LINES_FULL_DUPLEX:
        default:
            break;
    }

    switch (cfg->nss) {
        case SPI_NSS_SOFT:
            cr1 |= SPI_CR1_SSM_Msk;
            if (cfg->role == SPI_ROLE_MASTER) {
                cr1 |= SPI_CR1_SSI_Msk;
            }
            break;
        case SPI_NSS_HARD_OUTPUT:
            if (cfg->role == SPI_ROLE_MASTER) {
                cr2 |= SPI_CR2_SSOE_Msk;
            }
            break;
        case SPI_NSS_HARD_INPUT:
        default:
            break;
    }

    WRITE_REG(SPIx->CR2, cr2);
    WRITE_REG(SPIx->CR1, cr1);
    SET_BIT(SPIx->CR1, SPI_CR1_SPE_Msk);
}

void spi_enable(SPI_TypeDef *SPIx)
{
    SET_BIT(SPIx->CR1, SPI_CR1_SPE_Msk);
}

void spi_waitIdle(SPI_TypeDef *SPIx)
{
    if (!READ_BIT(SPIx->CR1, SPI_CR1_SPE_Msk)) return;

    uint32_t cr1 = SPIx->CR1;
    uint8_t is_rx_only = (READ_BIT(cr1, SPI_CR1_RXONLY_Msk) != 0UL) ||
                         ((READ_BIT(cr1, SPI_CR1_BIDIMODE_Msk) != 0UL) &&
                          (READ_BIT(cr1, SPI_CR1_BIDIOE_Msk) == 0UL));

    if (!is_rx_only) {
        while (!READ_BIT(SPIx->SR, SPI_SR_TXE_Msk));
    }
    while (READ_BIT(SPIx->SR, SPI_SR_BSY_Msk));
}

void spi_disable(SPI_TypeDef *SPIx)
{
    if (!READ_BIT(SPIx->CR1, SPI_CR1_SPE_Msk)) return;

    spi_waitIdle(SPIx);
    CLEAR_BIT(SPIx->CR1, SPI_CR1_SPE_Msk);
}

void spi_enableDMA(SPI_TypeDef *SPIx, uint8_t tx_en, uint8_t rx_en)
{
    if (tx_en) SET_BIT(SPIx->CR2, SPI_CR2_TXDMAEN_Msk);
    else       CLEAR_BIT(SPIx->CR2, SPI_CR2_TXDMAEN_Msk);

    if (rx_en) SET_BIT(SPIx->CR2, SPI_CR2_RXDMAEN_Msk);
    else       CLEAR_BIT(SPIx->CR2, SPI_CR2_RXDMAEN_Msk);
}

void spi_enableInterrupt(SPI_TypeDef *SPIx, uint8_t txe_en, uint8_t rxne_en, uint8_t err_en)
{
    if (txe_en)  SET_BIT(SPIx->CR2, SPI_CR2_TXEIE_Msk);
    else         CLEAR_BIT(SPIx->CR2, SPI_CR2_TXEIE_Msk);

    if (rxne_en) SET_BIT(SPIx->CR2, SPI_CR2_RXNEIE_Msk);
    else         CLEAR_BIT(SPIx->CR2, SPI_CR2_RXNEIE_Msk);

    if (err_en)  SET_BIT(SPIx->CR2, SPI_CR2_ERRIE_Msk);
    else         CLEAR_BIT(SPIx->CR2, SPI_CR2_ERRIE_Msk);
}

uint8_t spi_transfer8(SPI_TypeDef *SPIx, uint8_t data)
{
    while (!READ_BIT(SPIx->SR, SPI_SR_TXE_Msk));
    WRITE_REG(SPIx->DR, (uint32_t)data);
    while (!READ_BIT(SPIx->SR, SPI_SR_RXNE_Msk));
    return (uint8_t)(SPIx->DR & 0xFFUL);
}

uint16_t spi_transfer16(SPI_TypeDef *SPIx, uint16_t data)
{
    while (!READ_BIT(SPIx->SR, SPI_SR_TXE_Msk));
    WRITE_REG(SPIx->DR, (uint32_t)data);
    while (!READ_BIT(SPIx->SR, SPI_SR_RXNE_Msk));
    return (uint16_t)(SPIx->DR & 0xFFFFUL);
}

void spi_transmit8(SPI_TypeDef *SPIx, const uint8_t *data, uint16_t len)
{
    if (!data || len == 0U) return;

    for (uint16_t i = 0U; i < len; i++) {
        while (!READ_BIT(SPIx->SR, SPI_SR_TXE_Msk));
        WRITE_REG(SPIx->DR, (uint32_t)data[i]);
    }

    spi_waitIdle(SPIx);
    if (!READ_BIT(SPIx->CR1, SPI_CR1_BIDIMODE_Msk)) {
        spi_clearOvr(SPIx);
    }
}

void spi_transmit16(SPI_TypeDef *SPIx, const uint16_t *data, uint16_t len)
{
    if (!data || len == 0U) return;

    for (uint16_t i = 0U; i < len; i++) {
        while (!READ_BIT(SPIx->SR, SPI_SR_TXE_Msk));
        WRITE_REG(SPIx->DR, (uint32_t)data[i]);
    }

    spi_waitIdle(SPIx);
    if (!READ_BIT(SPIx->CR1, SPI_CR1_BIDIMODE_Msk)) {
        spi_clearOvr(SPIx);
    }
}

void spi_receive8(SPI_TypeDef *SPIx, uint8_t *buf, uint16_t len, uint8_t dummy)
{
    if (!buf || len == 0U) return;

    spi_clearOvr(SPIx);
    for (uint16_t i = 0U; i < len; i++) {
        buf[i] = spi_transfer8(SPIx, dummy);
    }
}
