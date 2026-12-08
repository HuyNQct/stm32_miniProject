#include "i2c.h"

#define I2C_DEFAULT_TIMEOUT     50000U

static void i2c_clearAddrFlag(I2C_TypeDef *I2Cx)
{
    volatile uint32_t dummy = I2Cx->SR1;
    dummy = I2Cx->SR2;
    (void)dummy;
}

static I2C_Status i2c_waitSR1Flag(I2C_TypeDef *I2Cx, uint32_t flag_msk)
{
    uint32_t timeout = I2C_DEFAULT_TIMEOUT;
    while (!READ_BIT(I2Cx->SR1, flag_msk)) {
        if (READ_BIT(I2Cx->SR1, I2C_SR1_AF_Msk)) {
            WRITE_REG(I2Cx->SR1, ~I2C_SR1_AF_Msk);
            SET_BIT(I2Cx->CR1, I2C_CR1_STOP_Msk);
            return I2C_ERR_NACK;
        }
        if (--timeout == 0U) {
            SET_BIT(I2Cx->CR1, I2C_CR1_STOP_Msk);
            return I2C_ERR_TIMEOUT;
        }
    }
    return I2C_OK;
}

static I2C_Status i2c_waitBusFree(I2C_TypeDef *I2Cx)
{
    uint32_t timeout = I2C_DEFAULT_TIMEOUT;
    while (READ_BIT(I2Cx->SR2, I2C_SR2_BUSY_Msk)) {
        if (--timeout == 0U) {
            return I2C_ERR_BUSY;
        }
    }
    return I2C_OK;
}

void i2c_init(I2C_TypeDef *I2Cx, uint32_t pclk1_hz, I2C_Speed speed)
{
    SET_BIT(I2Cx->CR1, I2C_CR1_SWRST_Msk);
    CLEAR_BIT(I2Cx->CR1, I2C_CR1_SWRST_Msk);

    uint32_t pclk1_mhz = pclk1_hz / 1000000U;
    if (pclk1_mhz < 2U)  pclk1_mhz = 2U;
    if (pclk1_mhz > 36U) pclk1_mhz = 36U;

    MODIFY_REG(I2Cx->CR2, I2C_CR2_FREQ_Msk, pclk1_mhz & I2C_CR2_FREQ_Msk);

    if (speed == I2C_SPEED_FAST_400K) {
        uint32_t ccr = pclk1_hz / (3U * (uint32_t)speed);
        if (ccr < 1U) ccr = 1U;
        WRITE_REG(I2Cx->CCR, I2C_CCR_FS_Msk | (ccr & I2C_CCR_CCR_Msk));

        uint32_t trise = ((pclk1_mhz * 300U) / 1000U) + 1U;
        WRITE_REG(I2Cx->TRISE, trise & I2C_TRISE_Msk);
    } else {
        uint32_t ccr = pclk1_hz / (2U * (uint32_t)speed);
        if (ccr < 4U) ccr = 4U;
        WRITE_REG(I2Cx->CCR, ccr & I2C_CCR_CCR_Msk);

        WRITE_REG(I2Cx->TRISE, (pclk1_mhz + 1U) & I2C_TRISE_Msk);
    }

    SET_BIT(I2Cx->CR1, I2C_CR1_PE_Msk);
}

I2C_Status i2c_isDeviceReady(I2C_TypeDef *I2Cx, uint8_t dev_addr_8bit)
{
    I2C_Status st = i2c_waitBusFree(I2Cx);
    if (st != I2C_OK) return st;

    SET_BIT(I2Cx->CR1, I2C_CR1_START_Msk);
    st = i2c_waitSR1Flag(I2Cx, I2C_SR1_SB_Msk);
    if (st != I2C_OK) return st;

    WRITE_REG(I2Cx->DR, (uint32_t)(dev_addr_8bit & ~0x01U));
    st = i2c_waitSR1Flag(I2Cx, I2C_SR1_ADDR_Msk);
    if (st != I2C_OK) return st;

    i2c_clearAddrFlag(I2Cx);
    SET_BIT(I2Cx->CR1, I2C_CR1_STOP_Msk);
    return I2C_OK;
}

I2C_Status i2c_transmit(I2C_TypeDef *I2Cx, uint8_t dev_addr_8bit, const uint8_t *data, uint16_t len)
{
    I2C_Status st = i2c_waitBusFree(I2Cx);
    if (st != I2C_OK) return st;

    SET_BIT(I2Cx->CR1, I2C_CR1_START_Msk);
    st = i2c_waitSR1Flag(I2Cx, I2C_SR1_SB_Msk);
    if (st != I2C_OK) return st;

    WRITE_REG(I2Cx->DR, (uint32_t)(dev_addr_8bit & ~0x01U));
    st = i2c_waitSR1Flag(I2Cx, I2C_SR1_ADDR_Msk);
    if (st != I2C_OK) return st;

    i2c_clearAddrFlag(I2Cx);

    for (uint16_t i = 0U; i < len; i++) {
        st = i2c_waitSR1Flag(I2Cx, I2C_SR1_TXE_Msk);
        if (st != I2C_OK) return st;
        WRITE_REG(I2Cx->DR, (uint32_t)data[i]);
    }

    st = i2c_waitSR1Flag(I2Cx, I2C_SR1_BTF_Msk);
    if (st != I2C_OK) return st;

    SET_BIT(I2Cx->CR1, I2C_CR1_STOP_Msk);
    return I2C_OK;
}

static I2C_Status i2c_receiveCore(I2C_TypeDef *I2Cx, uint8_t dev_addr_8bit, uint8_t *buf, uint16_t len)
{
    if (len == 0U) return I2C_OK;

    CLEAR_BIT(I2Cx->CR1, I2C_CR1_POS_Msk);
    SET_BIT(I2Cx->CR1, I2C_CR1_ACK_Msk);

    SET_BIT(I2Cx->CR1, I2C_CR1_START_Msk);
    I2C_Status st = i2c_waitSR1Flag(I2Cx, I2C_SR1_SB_Msk);
    if (st != I2C_OK) return st;

    WRITE_REG(I2Cx->DR, (uint32_t)(dev_addr_8bit | 0x01U));
    st = i2c_waitSR1Flag(I2Cx, I2C_SR1_ADDR_Msk);
    if (st != I2C_OK) return st;

    if (len == 1U) {
        CLEAR_BIT(I2Cx->CR1, I2C_CR1_ACK_Msk);
        i2c_clearAddrFlag(I2Cx);
        SET_BIT(I2Cx->CR1, I2C_CR1_STOP_Msk);

        st = i2c_waitSR1Flag(I2Cx, I2C_SR1_RXNE_Msk);
        if (st != I2C_OK) return st;
        buf[0] = (uint8_t)(I2Cx->DR & 0xFFUL);
    }
    else if (len == 2U) {
        SET_BIT(I2Cx->CR1, I2C_CR1_POS_Msk);
        i2c_clearAddrFlag(I2Cx);
        CLEAR_BIT(I2Cx->CR1, I2C_CR1_ACK_Msk);

        st = i2c_waitSR1Flag(I2Cx, I2C_SR1_BTF_Msk);
        if (st != I2C_OK) return st;

        SET_BIT(I2Cx->CR1, I2C_CR1_STOP_Msk);
        buf[0] = (uint8_t)(I2Cx->DR & 0xFFUL);
        buf[1] = (uint8_t)(I2Cx->DR & 0xFFUL);
        CLEAR_BIT(I2Cx->CR1, I2C_CR1_POS_Msk);
    }
    else {
        i2c_clearAddrFlag(I2Cx);
        uint16_t idx = 0U;
        uint16_t rem = len;

        while (rem > 3U) {
            st = i2c_waitSR1Flag(I2Cx, I2C_SR1_RXNE_Msk);
            if (st != I2C_OK) return st;
            buf[idx++] = (uint8_t)(I2Cx->DR & 0xFFUL);
            rem--;
        }

        st = i2c_waitSR1Flag(I2Cx, I2C_SR1_BTF_Msk);
        if (st != I2C_OK) return st;

        CLEAR_BIT(I2Cx->CR1, I2C_CR1_ACK_Msk);
        buf[idx++] = (uint8_t)(I2Cx->DR & 0xFFUL);

        st = i2c_waitSR1Flag(I2Cx, I2C_SR1_BTF_Msk);
        if (st != I2C_OK) return st;

        SET_BIT(I2Cx->CR1, I2C_CR1_STOP_Msk);
        buf[idx++] = (uint8_t)(I2Cx->DR & 0xFFUL);
        buf[idx]   = (uint8_t)(I2Cx->DR & 0xFFUL);
    }

    return I2C_OK;
}

I2C_Status i2c_receive(I2C_TypeDef *I2Cx, uint8_t dev_addr_8bit, uint8_t *buf, uint16_t len)
{
    I2C_Status st = i2c_waitBusFree(I2Cx);
    if (st != I2C_OK) return st;

    return i2c_receiveCore(I2Cx, dev_addr_8bit, buf, len);
}

I2C_Status i2c_memWrite(I2C_TypeDef *I2Cx, uint8_t dev_addr, uint16_t mem_addr, const uint8_t *data, uint16_t len)
{
    I2C_Status st = i2c_waitBusFree(I2Cx);
    if (st != I2C_OK) return st;

    SET_BIT(I2Cx->CR1, I2C_CR1_START_Msk);
    st = i2c_waitSR1Flag(I2Cx, I2C_SR1_SB_Msk);
    if (st != I2C_OK) return st;

    WRITE_REG(I2Cx->DR, (uint32_t)(dev_addr & ~0x01U));
    st = i2c_waitSR1Flag(I2Cx, I2C_SR1_ADDR_Msk);
    if (st != I2C_OK) return st;
    i2c_clearAddrFlag(I2Cx);

    st = i2c_waitSR1Flag(I2Cx, I2C_SR1_TXE_Msk);
    if (st != I2C_OK) return st;
    WRITE_REG(I2Cx->DR, (uint32_t)((mem_addr >> 8U) & 0xFFU));

    st = i2c_waitSR1Flag(I2Cx, I2C_SR1_TXE_Msk);
    if (st != I2C_OK) return st;
    WRITE_REG(I2Cx->DR, (uint32_t)(mem_addr & 0xFFU));

    for (uint16_t i = 0U; i < len; i++) {
        st = i2c_waitSR1Flag(I2Cx, I2C_SR1_TXE_Msk);
        if (st != I2C_OK) return st;
        WRITE_REG(I2Cx->DR, (uint32_t)data[i]);
    }

    st = i2c_waitSR1Flag(I2Cx, I2C_SR1_BTF_Msk);
    if (st != I2C_OK) return st;

    SET_BIT(I2Cx->CR1, I2C_CR1_STOP_Msk);
    return I2C_OK;
}

I2C_Status i2c_memRead(I2C_TypeDef *I2Cx, uint8_t dev_addr, uint16_t mem_addr, uint8_t *buf, uint16_t len)
{
    I2C_Status st = i2c_waitBusFree(I2Cx);
    if (st != I2C_OK) return st;

    SET_BIT(I2Cx->CR1, I2C_CR1_START_Msk);
    st = i2c_waitSR1Flag(I2Cx, I2C_SR1_SB_Msk);
    if (st != I2C_OK) return st;

    WRITE_REG(I2Cx->DR, (uint32_t)(dev_addr & ~0x01U));
    st = i2c_waitSR1Flag(I2Cx, I2C_SR1_ADDR_Msk);
    if (st != I2C_OK) return st;
    i2c_clearAddrFlag(I2Cx);

    st = i2c_waitSR1Flag(I2Cx, I2C_SR1_TXE_Msk);
    if (st != I2C_OK) return st;
    WRITE_REG(I2Cx->DR, (uint32_t)((mem_addr >> 8U) & 0xFFU));

    st = i2c_waitSR1Flag(I2Cx, I2C_SR1_TXE_Msk);
    if (st != I2C_OK) return st;
    WRITE_REG(I2Cx->DR, (uint32_t)(mem_addr & 0xFFU));

    st = i2c_waitSR1Flag(I2Cx, I2C_SR1_BTF_Msk);
    if (st != I2C_OK) return st;

    return i2c_receiveCore(I2Cx, dev_addr, buf, len);
}