#include "board_init.h"
#include "irq_config.h"
#include "usart_utils.h"
#include "rta_protocol.h"
#include "gpio.h"
#include "i2s_player.h"
#include "systick.h"

int main(void)
{
    board_init();
    uint32_t last_led_ms = 0U;

    while (1)
    {
        app_processButtonEvent();

        i2s_player_task();

        if (!i2s_player_isPlaying())
        {
            audio_process();
        }

        uint32_t blink_interval_ms = 1500U;
        if (i2s_player_isPlaying())
        {
            blink_interval_ms = 150U;       // dang phat am thanh
        }
        else
        {
            uint16_t flags = app_getStatusFlags();
            if (flags & RTA_FLAG_PARITY_ERR) {  // dang thu loi parity
                blink_interval_ms = 80U;
            }
            else if (flags & RTA_FLAG_STREAM_EN) {
                blink_interval_ms = 500U;       // chay binh thuong
            }
        }

        uint32_t now = systick_getTick();
        if (now - last_led_ms >= blink_interval_ms) {
            last_led_ms = now;
            gpio_toggle(LED_GPIO_PORT, LED_GPIO_PIN);
        }
    }
}