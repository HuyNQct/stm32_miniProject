#include "nvic.h"

void nvic_disableIRQ(IRQn_Type irqn)
{
    WRITE_REG(NVIC->ICER[irqn >> 5], 1UL << (irqn & 0x1FU));
}

void nvic_enableIRQ(IRQn_Type irqn)
{
    WRITE_REG(NVIC->ISER[irqn >> 5], 1UL << (irqn & 0x1FU));
}

void nvic_clearPendingIRQ(IRQn_Type irqn)
{
    WRITE_REG(NVIC->ICPR[irqn >> 5], 1UL << (irqn & 0x1FU));
}