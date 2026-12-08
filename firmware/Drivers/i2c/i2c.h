#ifndef STM32_BAREMETAL_I2C_H
#define STM32_BAREMETAL_I2C_H

#include <stdint.h>
#include "stm32f10x.h"

// --- I2C_CR1 ---
#define I2C_CR1_PE_Msk              (1UL << 0U)
#define I2C_CR1_START_Msk           (1UL << 8U)
#define I2C_CR1_STOP_Msk            (1UL << 9U)
#define I2C_CR1_ACK_Msk             (1UL << 10U)
#define I2C_CR1_POS_Msk             (1UL << 11U)
#define I2C_CR1_SWRST_Msk           (1UL << 15U)

// --- I2C_CR2 ---
#define I2C_CR2_FREQ_Pos            0U
#define I2C_CR2_FREQ_Msk            (0x3FUL << I2C_CR2_FREQ_Pos)

// --- I2C_SR1 ---
#define I2C_SR1_SB_Msk              (1UL << 0U)
#define I2C_SR1_ADDR_Msk            (1UL << 1U)
#define I2C_SR1_BTF_Msk             (1UL << 2U)
#define I2C_SR1_STOPF_Msk           (1UL << 4U)
#define I2C_SR1_RXNE_Msk            (1UL << 6U)
#define I2C_SR1_TXE_Msk             (1UL << 7U)
#define I2C_SR1_BERR_Msk            (1UL << 8U)
#define I2C_SR1_ARLO_Msk            (1UL << 9U)
#define I2C_SR1_AF_Msk              (1UL << 10U)
#define I2C_SR1_OVR_Msk             (1UL << 11U)

// --- I2C_SR2 ---
#define I2C_SR2_MSL_Msk             (1UL << 0U)
#define I2C_SR2_BUSY_Msk            (1UL << 1U)
#define I2C_SR2_TRA_Msk             (1UL << 2U)

// --- I2C_CCR ---
#define I2C_CCR_CCR_Msk             (0xFFFUL << 0U)
#define I2C_CCR_DUTY_Msk            (1UL << 14U)
#define I2C_CCR_FS_Msk              (1UL << 15U)

// --- I2C_TRISE ---
#define I2C_TRISE_Msk               (0x3FUL << 0U)

typedef enum {
    I2C_SPEED_STANDARD_100K = 100000U,
    I2C_SPEED_FAST_400K     = 400000U
} I2C_Speed;

typedef enum {
    I2C_OK = 0U,
    I2C_ERR_TIMEOUT,
    I2C_ERR_NACK,
    I2C_ERR_BUSY
} I2C_Status;

void i2c_init(I2C_TypeDef *I2Cx, uint32_t pclk1_hz, I2C_Speed speed);

I2C_Status i2c_isDeviceReady(I2C_TypeDef *I2Cx, uint8_t dev_addr_8bit);

I2C_Status i2c_transmit(I2C_TypeDef *I2Cx, uint8_t dev_addr_8bit, const uint8_t *data, uint16_t len);
I2C_Status i2c_receive(I2C_TypeDef *I2Cx, uint8_t dev_addr_8bit, uint8_t *buf, uint16_t len);

I2C_Status i2c_memWrite(I2C_TypeDef *I2Cx, uint8_t dev_addr, uint16_t mem_addr, const uint8_t *data, uint16_t len);
I2C_Status i2c_memRead(I2C_TypeDef *I2Cx, uint8_t dev_addr, uint16_t mem_addr, uint8_t *buf, uint16_t len);

#endif // STM32_BAREMETAL_I2C_H