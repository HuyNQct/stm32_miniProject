#include "exti.h"

void exti_config(uint8_t line, EXTI_Port port, EXTI_Trigger trig)
{
    if (line > 15U) return;

    MODIFY_REG(AFIO->EXTICR[line >> 2U], AFIO_EXTICR_Msk(line), AFIO_EXTICR_Val(line, port));

    if (trig & EXTI_TRIG_RISING)
        SET_BIT(EXTI->RTSR, EXTI_LINE_Msk(line));
    else
        CLEAR_BIT(EXTI->RTSR, EXTI_LINE_Msk(line));

    if (trig & EXTI_TRIG_FALLING)
        SET_BIT(EXTI->FTSR, EXTI_LINE_Msk(line));
    else
        CLEAR_BIT(EXTI->FTSR, EXTI_LINE_Msk(line));

    WRITE_REG(EXTI->PR, EXTI_LINE_Msk(line));
    SET_BIT(EXTI->IMR, EXTI_LINE_Msk(line));
}

void exti_enable(uint8_t line)
{
    if (line > 19U) return;
    SET_BIT(EXTI->IMR, EXTI_LINE_Msk(line));
}

void exti_disable(uint8_t line)
{
    if (line > 19U) return;
    CLEAR_BIT(EXTI->IMR, EXTI_LINE_Msk(line));
}

uint8_t exti_isPending(uint8_t line)
{
    if (line > 19U) return 0U;
    return (READ_BIT(EXTI->PR, EXTI_LINE_Msk(line)) != 0UL) ? 1U : 0U;
}

void exti_clearPending(uint8_t line)
{
    if (line > 19U) return;
    WRITE_REG(EXTI->PR, EXTI_LINE_Msk(line));
}