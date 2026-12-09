#ifndef STM32_BAREMETAL_SPI_H
#define STM32_BAREMETAL_SPI_H

#include <stdint.h>
#include "stm32f10x.h"

// --- SPI_CR1 ---
#define SPI_CR1_CPHA_Msk            (1UL << 0U)
#define SPI_CR1_CPOL_Msk            (1UL << 1U)
#define SPI_CR1_MSTR_Msk            (1UL << 2U)
#define SPI_CR1_BR_Pos              (3U)
#define SPI_CR1_BR_Msk              (0x7UL << SPI_CR1_BR_Pos)
#define SPI_CR1_SPE_Msk             (1UL << 6U)
#define SPI_CR1_LSBFIRST_Msk        (1UL << 7U)
#define SPI_CR1_SSI_Msk             (1UL << 8U)
#define SPI_CR1_SSM_Msk             (1UL << 9U)
#define SPI_CR1_RXONLY_Msk          (1UL << 10U)
#define SPI_CR1_DFF_Msk             (1UL << 11U)
#define SPI_CR1_CRCNEXT_Msk         (1UL << 12U)
#define SPI_CR1_CRCEN_Msk           (1UL << 13U)
#define SPI_CR1_BIDIOE_Msk          (1UL << 14U)
#define SPI_CR1_BIDIMODE_Msk        (1UL << 15U)

// --- SPI_CR2 ---
#define SPI_CR2_RXDMAEN_Msk         (1UL << 0U)
#define SPI_CR2_TXDMAEN_Msk         (1UL << 1U)
#define SPI_CR2_SSOE_Msk            (1UL << 2U)
#define SPI_CR2_ERRIE_Msk           (1UL << 5U)
#define SPI_CR2_RXNEIE_Msk          (1UL << 6U)
#define SPI_CR2_TXEIE_Msk           (1UL << 7U)

// --- SPI_SR ---
#define SPI_SR_RXNE_Msk             (1UL << 0U)
#define SPI_SR_TXE_Msk              (1UL << 1U)
#define SPI_SR_CHSIDE_Msk           (1UL << 2U)
#define SPI_SR_UDR_Msk              (1UL << 3U)
#define SPI_SR_CRCERR_Msk           (1UL << 4U)
#define SPI_SR_MODF_Msk             (1UL << 5U)
#define SPI_SR_OVR_Msk              (1UL << 6U)
#define SPI_SR_BSY_Msk              (1UL << 7U)

typedef enum {
    SPI_ROLE_SLAVE  = 0U,
    SPI_ROLE_MASTER = 1U
} SPI_Role;

typedef enum {
    SPI_MODE_0 = 0U,    // CPOL = 0, CPHA = 0
    SPI_MODE_1 = 1U,    // CPOL = 0, CPHA = 1
    SPI_MODE_2 = 2U,    // CPOL = 1, CPHA = 0
    SPI_MODE_3 = 3U     // CPOL = 1, CPHA = 1
} SPI_Mode;

typedef enum {
    SPI_BR_DIV2   = 0x0U,
    SPI_BR_DIV4   = 0x1U,
    SPI_BR_DIV8   = 0x2U,
    SPI_BR_DIV16  = 0x3U,
    SPI_BR_DIV32  = 0x4U,
    SPI_BR_DIV64  = 0x5U,
    SPI_BR_DIV128 = 0x6U,
    SPI_BR_DIV256 = 0x7U
} SPI_BaudPrescaler;

typedef enum {
    SPI_DATASIZE_8BIT  = 0U,
    SPI_DATASIZE_16BIT = 1U
} SPI_DataSize;

typedef enum {
    SPI_BITORDER_MSB_FIRST = 0U,
    SPI_BITORDER_LSB_FIRST = 1U
} SPI_BitOrder;

typedef enum {
    SPI_DIR_2LINES_FULL_DUPLEX = 0U,
    SPI_DIR_2LINES_RXONLY      = 1U,
    SPI_DIR_1LINE_TX           = 2U,
    SPI_DIR_1LINE_RX           = 3U
} SPI_Direction;

typedef enum {
    SPI_NSS_SOFT        = 0U,
    SPI_NSS_HARD_INPUT  = 1U,
    SPI_NSS_HARD_OUTPUT = 2U
} SPI_NssMode;

typedef struct {
    SPI_Role          role;
    SPI_Mode          mode;
    SPI_BaudPrescaler baud_div;
    SPI_DataSize      data_size;
    SPI_BitOrder      bit_order;
    SPI_Direction     direction;
    SPI_NssMode       nss;
} SPI_Config;

void spi_init(SPI_TypeDef *SPIx, const SPI_Config *cfg);
void spi_enable(SPI_TypeDef *SPIx);
void spi_disable(SPI_TypeDef *SPIx);
void spi_waitIdle(SPI_TypeDef *SPIx);

void spi_enableDMA(SPI_TypeDef *SPIx, uint8_t tx_en, uint8_t rx_en);
void spi_enableInterrupt(SPI_TypeDef *SPIx, uint8_t txe_en, uint8_t rxne_en, uint8_t err_en);

uint8_t spi_transfer8(SPI_TypeDef *SPIx, uint8_t data);
uint16_t spi_transfer16(SPI_TypeDef *SPIx, uint16_t data);

void spi_transmit8(SPI_TypeDef *SPIx, const uint8_t *data, uint16_t len);
void spi_transmit16(SPI_TypeDef *SPIx, const uint16_t *data, uint16_t len);
void spi_receive8(SPI_TypeDef *SPIx, uint8_t *buf, uint16_t len, uint8_t dummy);

#endif // STM32_BAREMETAL_SPI_H
