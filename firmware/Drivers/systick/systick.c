#include "systick.h"

static volatile uint32_t s_tick_ms = 0U;

void systick_init(uint32_t hclk_hz)
{
    uint32_t reload = (hclk_hz / 1000U) - 1U;
    WRITE_REG(SysTick->LOAD, reload & SYSTICK_LOAD_RELOAD_Msk);
    WRITE_REG(SysTick->VAL, 0UL);
    WRITE_REG(SysTick->CTRL, SYSTICK_CTRL_CLKSOURCE_Msk |   // Processor clock (AHB)
                             SYSTICK_CTRL_TICKINT_Msk   |   // Counting down to zero to asserts the SysTick exception request.
                             SYSTICK_CTRL_ENABLE_Msk);      // Enable counter
}

uint32_t systick_getTick(void)
{
    return s_tick_ms;
}

void systick_delayMs(uint32_t ms)
{
    uint32_t start = s_tick_ms;
    while ((s_tick_ms - start) < ms);
}

void SysTick_Handler(void)
{
    s_tick_ms++;
}