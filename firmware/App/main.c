#include "board_init.h"
#include "irq_config.h"
#include "usart_utils.h"
#include "rta_protocol.h"
#include "gpio.h"
#include "systick.h"

int main(void)
{
    board_init();
    uint32_t last_led_ms = 0U;

    while (1)
    {
        app_processButtonEvent();

        audio_process();

        uint16_t flags = app_getStatusFlags();
        uint32_t blink_interval_ms = 1500U;

        if (flags & RTA_FLAG_PARITY_ERR) {
            blink_interval_ms = 100U;
        } else if (flags & RTA_FLAG_STREAM_EN) {
            blink_interval_ms = 500U;
        }

        uint32_t now = systick_getTick();
        if (now - last_led_ms >= blink_interval_ms) {
            last_led_ms = now;
            gpio_toggle(LED_GPIO_PORT, LED_GPIO_PIN);
        }
    }
}