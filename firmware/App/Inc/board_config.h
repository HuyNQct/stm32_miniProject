#ifndef STM32_BAREMETAL_BOARD_CONFIG_H
#define STM32_BAREMETAL_BOARD_CONFIG_H

#include "stm32f10x.h"

// --- Audio ---
#define AUDIO_SAMPLE_RATE       40000UL
#define AUDIO_HALF_BUF_LEN      512U
#define AUDIO_FULL_BUF_LEN      (AUDIO_HALF_BUF_LEN * 2U)
#define AUDIO_PACKED_BYTES      ((AUDIO_HALF_BUF_LEN * 3U) / 2U) // 768 bytes

// --- Micro ---
#define MIC_ADC             ADC1
#define MIC_ADC_CHANNEL     0U      // ADC1_IN0 - PA0
#define MIC_DMA_CHANNEL     DMA1_Channel(1)
#define MIC_GPIO_PORT       GPIOA
#define MIC_GPIO_PIN        0U

// --- Simulated I2S ---
#define I2S_SPI                 SPI1
#define I2S_SPI_DMA_CHANNEL     DMA1_Channel(3)
#define I2S_BCLK_PORT           GPIOA
#define I2S_BCLK_PIN            5U
#define I2S_DIN_PORT            GPIOA
#define I2S_DIN_PIN             7U
#define I2S_LRC_TIM             TIM1
#define I2S_LRC_PORT            GPIOA
#define I2S_LRC_PIN             8U
#define I2S_ETR_PORT            GPIOA
#define I2S_ETR_PIN             12U

// --- Led ---
#define LED_GPIO_PORT       GPIOC
#define LED_GPIO_PIN        13U

// --- Button ---
#define BTN_GPIO_PORT       GPIOB
#define BTN_GPIO_PIN        0U
#define BTN_EXTI_LINE       0U

// --- USART ---
#define USART_DATA       USART1
#define USART_BAUDRATE   921600UL


#endif //STM32_BAREMETAL_BOARD_CONFIG_H
