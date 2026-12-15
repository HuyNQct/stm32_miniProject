cmake_minimum_required(VERSION 3.20)

set(CMAKE_SYSTEM_NAME Generic)
set(CMAKE_SYSTEM_PROCESSOR arm)
set(CMAKE_C_COMPILER_WORKS 1)
set(CMAKE_ASM_COMPILER_WORKS 1)

# CHỈ ĐỊNH COMPILER (ưu tiên PATH, fallback đường dẫn cài đặt mặc định trên Windows)
file(GLOB _ARM_GCC_HINTS
        "C:/Program Files (x86)/Arm GNU Toolchain arm-none-eabi/*/bin"
        "C:/Program Files/Arm GNU Toolchain arm-none-eabi/*/bin"
)
find_program(ARM_GCC_C arm-none-eabi-gcc HINTS ${_ARM_GCC_HINTS})
find_program(ARM_GCC_CXX arm-none-eabi-g++ HINTS ${_ARM_GCC_HINTS})
if(ARM_GCC_C)
    set(CMAKE_C_COMPILER "${ARM_GCC_C}")
    set(CMAKE_ASM_COMPILER "${ARM_GCC_C}")
else()
    set(CMAKE_C_COMPILER arm-none-eabi-gcc)
    set(CMAKE_ASM_COMPILER arm-none-eabi-gcc)
endif()
if(ARM_GCC_CXX)
    set(CMAKE_CXX_COMPILER "${ARM_GCC_CXX}")
else()
    set(CMAKE_CXX_COMPILER arm-none-eabi-g++)
endif()

# LỆNH PROJECT KHỞI TẠO
project(stm32_baremetal C ASM)

# Cấu hình kiến trúc lõi Cortex-M3
set(CPU_FLAGS "-mcpu=cortex-m3 -mthumb")
set(CMAKE_C_FLAGS "${CPU_FLAGS} -O0 -g3 -Wall -ffunction-sections -fdata-sections")
set(CMAKE_ASM_FLAGS "${CPU_FLAGS} -g3 -x assembler-with-cpp")

# Chỉ điểm thư mục header
include_directories(
        App
        MCU
        Drivers/crc
        Drivers/rcc
        Drivers/gpio
        Drivers/exti
        Drivers/nvic
        Drivers/systick
        Drivers/usart
        Drivers/dma
        Drivers/adc
        Drivers/spi
        Drivers/tim
        App/Inc
)

# Cấu hình Linker Script
set(LINKER_SCRIPT ${CMAKE_SOURCE_DIR}/Linker/stm32f103.ld)
set(CMAKE_EXE_LINKER_FLAGS "-T${LINKER_SCRIPT} -Wl,--gc-sections --specs=nano.specs")

# Build
file(GLOB_RECURSE SOURCES "App/*.c" "MCU/*.c" "MCU/*.s" "Drivers/*.c")
add_executable(${PROJECT_NAME}.elf ${SOURCES})