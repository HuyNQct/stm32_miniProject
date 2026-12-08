#include "gpio.h"

void gpio_setOutput(GPIO_TypeDef *GPIOx, uint8_t pin, GPIO_MODE mode, GPIO_OUT_CNF conf)
{
    if (pin > 15) return;
    uint32_t val = ((uint32_t)conf << 2) | (uint32_t)mode;
    if (pin < 8)
    {
        MODIFY_REG(GPIOx->CRL, GPIO_CRL_MODE_Msk(pin) | GPIO_CRL_CNF_Msk(pin), val << (pin * 4));
    }
    if (pin >= 8)
    {
        MODIFY_REG(GPIOx->CRH, GPIO_CRH_MODE_Msk(pin) | GPIO_CRH_CNF_Msk(pin), val << ((pin - 8) * 4));
    }
}

void gpio_setInput(GPIO_TypeDef *GPIOx, uint8_t pin, GPIO_IN_CNF conf)
{
    if (pin > 15) return;
    uint32_t val = (uint32_t)conf << 2;
    if (pin < 8)
    {
        MODIFY_REG(GPIOx->CRL, GPIO_CRL_MODE_Msk(pin) | GPIO_CRL_CNF_Msk(pin), val << (pin * 4));
    }
    if (pin >= 8)
    {
        MODIFY_REG(GPIOx->CRH, GPIO_CRH_MODE_Msk(pin) | GPIO_CRH_CNF_Msk(pin), val << ((pin - 8) * 4));
    }
}

void gpio_write(GPIO_TypeDef *GPIOx, uint8_t pin, uint8_t state)
{
    if (pin > 15) return;
    if (state)
        WRITE_REG(GPIOx->BSRR, GPIO_BSRR_BS_Msk(pin));
    else
        WRITE_REG(GPIOx->BSRR, GPIO_BSRR_BR_Msk(pin));
}

uint8_t gpio_read(GPIO_TypeDef *GPIOx, uint8_t pin)
{
    if (pin > 15) return 0;
    return (READ_BIT(GPIOx->IDR, GPIO_IDR_Msk(pin)) == 0UL) ? 0U : 1U;
}

void gpio_toggle(GPIO_TypeDef *GPIOx, uint8_t pin)
{
    if (pin > 15) return;
    TOGGLE_BIT(GPIOx->ODR, GPIO_ODR_Msk(pin));
}

