# STM32F103 Baremetal Mini-Project

A small learning project built on the **STM32F103 (Blue Pill)** with a **Python** desktop interface.

![STM32F103 Audio RTA Dashboard](assets/rta_dashboard.png)

## Overview

* **Audio Capture & Streaming:** Records analog audio via the **MAX4466** microphone module, samples using **ADC** triggered by Timer, and transfers data to RAM via **DMA**. The CPU packs the samples and sends them to the PC over **UART** (`921600 bps`), using hardware **CRC** and parity checking to verify data integrity.
* **PC Visualization by Python:** Displays real-time RTA spectrum waves, a waterfall spectrogram, and link telemetry.
* **Recording & Playback:** Captures audio on the PC and streams it back to the STM32 for playback through a **MAX98357** amplifier and mini speaker, using an **emulated I2S protocol** built with **Timer** and **SPI**.
