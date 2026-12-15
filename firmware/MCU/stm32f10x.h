#ifndef STM32_BAREMETAL_STM32F10X_H
#define STM32_BAREMETAL_STM32F10X_H

#include <stdint.h>

#define GEN_MASK(WIDTH, POS)        (((1UL << (WIDTH)) - 1UL) << (POS))

// ============================
// BIT OPERATION
// ============================
#define SET_BIT(REG, BIT)           ((REG |= (BIT)))
#define CLEAR_BIT(REG, BIT)         ((REG &= ~(BIT)))
#define READ_BIT(REG, BIT)          ((REG & (BIT)))
#define TOGGLE_BIT(REG, BIT)        ((REG ^= (BIT)))
#define WRITE_REG(REG, VAL)         ((REG) = (VAL))
#define READ_REG(REG)               ((REG))
#define MODIFY_REG(REG, CLEARMASK, SETMASK)     WRITE_REG((REG), (((READ_REG(REG)) & (~(CLEARMASK))) | (SETMASK)))

// ============================
// BASE ADDRESS
// ============================
#define PERIPH_BASE  0x40000000UL
#define SYS_BASE     0xE000E000UL
#define APB1_BASE    (PERIPH_BASE + 0x00000UL)
#define APB2_BASE    (PERIPH_BASE + 0x10000UL)
#define AHB_BASE     (PERIPH_BASE + 0x18000UL)
#define SYSTICK_BASE (SYS_BASE + 0x0010UL)
#define NVIC_BASE    (SYS_BASE + 0x0100UL)

// AHB
#define CRC_BASE     (AHB_BASE + 0xB000UL)
#define DMA1_BASE    (AHB_BASE + 0x8000UL)
#define DMA2_BASE    (AHB_BASE + 0x8400UL)
#define DMA1_Channel1_BASE  (DMA1_BASE + 0x08UL)
#define DMA2_Channel1_BASE  (DMA2_BASE + 0x08UL)
#define RCC_BASE     (AHB_BASE + 0x9000UL)
#define FLASH_BASE   (AHB_BASE + 0xA000UL)

// APB2
#define AFIO_BASE    (APB2_BASE + 0x0000UL)
#define EXTI_BASE    (APB2_BASE + 0x0400UL)
#define GPIOA_BASE   (APB2_BASE + 0x0800UL)
#define GPIOB_BASE   (APB2_BASE + 0x0C00UL)
#define GPIOC_BASE   (APB2_BASE + 0x1000UL)
#define ADC1_BASE    (APB2_BASE + 0x2400UL)
#define ADC2_BASE    (APB2_BASE + 0x2800UL)
#define TIM1_BASE    (APB2_BASE + 0x2C00UL)
#define SPI1_BASE    (APB2_BASE + 0x3000UL)
#define USART1_BASE  (APB2_BASE + 0x3800UL)

// APB1
#define TIM2_BASE    (APB1_BASE + 0x0000UL)
#define TIM3_BASE    (APB1_BASE + 0x0400UL)
#define TIM4_BASE    (APB1_BASE + 0x0800UL)
#define SPI2_BASE    (APB1_BASE + 0x3800UL)
#define SPI3_BASE    (APB1_BASE + 0x3C00UL)
#define USART2_BASE  (APB1_BASE + 0x4400UL)
#define USART3_BASE  (APB1_BASE + 0x4800UL)
#define I2C1_BASE    (APB1_BASE + 0x5400UL)
#define I2C2_BASE    (APB1_BASE + 0x5800UL)


// ============================
// REG STRUCT
// ============================

// AHB
typedef struct {
    volatile uint32_t DR;
    volatile uint32_t IDR;
    volatile uint32_t CR;
} CRC_TypeDef;

typedef struct {
    volatile uint32_t ISR;
    volatile uint32_t IFCR;
} DMA_TypeDef;

typedef struct {
    volatile uint32_t CCR;
    volatile uint32_t CNDTR;
    volatile uint32_t CPAR;
    volatile uint32_t CMAR;
    uint32_t RESERVED;
} DMA_Channel_TypeDef;

typedef struct {
    volatile uint32_t CR;
    volatile uint32_t CFGR;
    volatile uint32_t CIR;
    volatile uint32_t APB2RSTR;
    volatile uint32_t APB1RSTR;
    volatile uint32_t AHBENR;
    volatile uint32_t APB2ENR;
    volatile uint32_t APB1ENR;
} RCC_TypeDef;

typedef struct {
    volatile uint32_t ACR;
    volatile uint32_t KEYR;
    volatile uint32_t OPTKEYR;
    volatile uint32_t SR;
    volatile uint32_t CR;
    volatile uint32_t OBR;
    volatile uint32_t WRPR;
} FLASH_TypeDef;

// APB2
typedef struct {
    volatile uint32_t EVCR;
    volatile uint32_t MAPR;
    volatile uint32_t EXTICR[4];
    uint32_t reserved;
    volatile uint32_t MAPR2;
} AFIO_TypeDef;

typedef struct {
    volatile uint32_t IMR;
    volatile uint32_t EMR;
    volatile uint32_t RTSR;
    volatile uint32_t FTSR;
    volatile uint32_t SWIER;
    volatile uint32_t PR;
} EXTI_TypeDef;

typedef struct {
    volatile uint32_t CRL;
    volatile uint32_t CRH;
    volatile uint32_t IDR;
    volatile uint32_t ODR;
    volatile uint32_t BSRR;
    volatile uint32_t BRR;
    volatile uint32_t LCKR;
} GPIO_TypeDef;

typedef struct
{
    volatile uint32_t SR;
    volatile uint32_t CR1;
    volatile uint32_t CR2;
    volatile uint32_t SMPR1;
    volatile uint32_t SMPR2;
    volatile uint32_t JOFR1;
    volatile uint32_t JOFR2;
    volatile uint32_t JOFR3;
    volatile uint32_t JOFR4;
    volatile uint32_t HTR;
    volatile uint32_t LTR;
    volatile uint32_t SQR1;
    volatile uint32_t SQR2;
    volatile uint32_t SQR3;
    volatile uint32_t JSQR;
    volatile uint32_t JDR1;
    volatile uint32_t JDR2;
    volatile uint32_t JDR3;
    volatile uint32_t JDR4;
    volatile uint32_t DR;
} ADC_TypeDef;

typedef struct
{
    volatile uint32_t CR1;
    volatile uint32_t CR2;
    volatile uint32_t SMCR;
    volatile uint32_t DIER;
    volatile uint32_t SR;
    volatile uint32_t EGR;
    volatile uint32_t CCMR1;
    volatile uint32_t CCMR2;
    volatile uint32_t CCER;
    volatile uint32_t CNT;
    volatile uint32_t PSC;
    volatile uint32_t ARR;
    volatile uint32_t RCR;
    volatile uint32_t CCR1;
    volatile uint32_t CCR2;
    volatile uint32_t CCR3;
    volatile uint32_t CCR4;
    volatile uint32_t BDTR;
    volatile uint32_t DCR;
    volatile uint32_t DMAR;
} AC_TIM_TypeDef;

typedef struct {
    volatile uint32_t CR1;
    volatile uint32_t CR2;
    volatile uint32_t SR;
    volatile uint32_t DR;
    volatile uint32_t CRCPR;
    volatile uint32_t RXCRCR;
    volatile uint32_t TXCRCR;
    volatile uint32_t I2SCFGR;
    volatile uint32_t I2SPR;
} SPI_TypeDef;

typedef struct
{
    volatile uint32_t SR;
    volatile uint32_t DR;
    volatile uint32_t BRR;
    volatile uint32_t CR1;
    volatile uint32_t CR2;
    volatile uint32_t CR3;
    volatile uint32_t GTPR;
} USART_TypeDef;

// APB1
typedef struct {
    volatile uint32_t CR1;
    volatile uint32_t CR2;
    volatile uint32_t OAR1;
    volatile uint32_t OAR2;
    volatile uint32_t DR;
    volatile uint32_t SR1;
    volatile uint32_t SR2;
    volatile uint32_t CCR;
    volatile uint32_t TRISE;
} I2C_TypeDef;

typedef struct
{
    volatile uint32_t CR1;
    volatile uint32_t CR2;
    volatile uint32_t SMCR;
    volatile uint32_t DIER;
    volatile uint32_t SR;
    volatile uint32_t EGR;
    volatile uint32_t CCMR1;
    volatile uint32_t CCMR2;
    volatile uint32_t CCER;
    volatile uint32_t CNT;
    volatile uint32_t PSC;
    volatile uint32_t ARR;
    volatile uint32_t RCR;
    volatile uint32_t CCR1;
    volatile uint32_t CCR2;
    volatile uint32_t CCR3;
    volatile uint32_t CCR4;
    volatile uint32_t BDTR;
    volatile uint32_t DCR;
    volatile uint32_t DMAR;
} TIM_TypeDef;

// Cortex M3
typedef struct {
    volatile uint32_t CTRL;
    volatile uint32_t LOAD;
    volatile uint32_t VAL;
    volatile uint32_t CALIB;
} SysTick_TypeDef;

typedef struct
{
    volatile uint32_t ISER[3];
    uint32_t reserved0[29];
    volatile uint32_t ICER[3];
    uint32_t reserved1[29];
    volatile uint32_t ISPR[3];
    uint32_t reserved2[29];
    volatile uint32_t ICPR[3];
    uint32_t reserved3[29];
    volatile uint32_t IABR[3];
    uint32_t reserved4[61];
    volatile uint32_t IPR[21];
    uint32_t reserved5[683];
    volatile uint32_t STIR;
} NVIC_TypeDef;


// ============================
// PERI INSTANCE
// ============================

// AHB
#define CRC             ((CRC_TypeDef *)CRC_BASE)
#define DMA1            ((DMA_TypeDef *)DMA1_BASE)
#define DMA2            ((DMA_TypeDef *)DMA2_BASE)
#define DMA1_Channel(N) ((DMA_Channel_TypeDef *)(DMA1_Channel1_BASE + ((uint32_t)((N) - 1U) * 0x14UL)))
#define DMA2_Channel(N) ((DMA_Channel_TypeDef *)(DMA2_Channel1_BASE + ((uint32_t)((N) - 1U) * 0x14UL)))
#define RCC             ((RCC_TypeDef *)RCC_BASE)
#define FLASH           ((FLASH_TypeDef *)FLASH_BASE)

// APB2
#define AFIO     ((AFIO_TypeDef *)AFIO_BASE)
#define EXTI     ((EXTI_TypeDef *)EXTI_BASE)
#define GPIOA    ((GPIO_TypeDef *)GPIOA_BASE)
#define GPIOB    ((GPIO_TypeDef *)GPIOB_BASE)
#define GPIOC    ((GPIO_TypeDef *)GPIOC_BASE)
#define ADC1     ((ADC_TypeDef *)ADC1_BASE)
#define ADC2     ((ADC_TypeDef *)ADC2_BASE)
#define TIM1     ((TIM_TypeDef *)TIM1_BASE)
#define SPI1     ((SPI_TypeDef *)SPI1_BASE)
#define USART1   ((USART_TypeDef *)USART1_BASE)

// APB1
#define TIM2     ((TIM_TypeDef *)TIM2_BASE)
#define TIM3     ((TIM_TypeDef *)TIM3_BASE)
#define TIM4     ((TIM_TypeDef *)TIM4_BASE)
#define SPI2     ((SPI_TypeDef *)SPI2_BASE)
#define SPI3     ((SPI_TypeDef *)SPI3_BASE)
#define USART2   ((USART_TypeDef *)USART2_BASE)
#define USART3   ((USART_TypeDef *)USART3_BASE)
#define I2C1     ((I2C_TypeDef *)I2C1_BASE)
#define I2C2     ((I2C_TypeDef *)I2C2_BASE)

// Cortex M3
#define SysTick  ((SysTick_TypeDef *)SYSTICK_BASE)
#define NVIC     ((NVIC_TypeDef *)NVIC_BASE)



#define FLASH_ACR_LATENCY_Msk   (7UL)
#define FLASH_ACR_LATENCY_0     (0UL)
#define FLASH_ACR_LATENCY_1     (1UL)
#define FLASH_ACR_LATENCY_2     (2UL)
#define FLASH_ACR_PRFTBE_Msk    (1UL << 4)

#endif //STM32_BAREMETAL_STM32F10X_H
