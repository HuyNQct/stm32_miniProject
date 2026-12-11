# STM32F103 Baremetal Mini-Project

A small learning project built on the **STM32F103 (Blue Pill)** with a **Python** desktop interface.

![STM32F103 Audio RTA Dashboard](assets/rta_dashboard.png)

## Overview

* **Audio Capture & Streaming:** Records analog audio via the **MAX4466** microphone module, samples using **ADC** triggered by Timer, and transfers data to RAM via **DMA**. The CPU packs the samples and sends them to the PC over **UART** (`921600 bps`, `8E1`), using hardware **CRC** and parity checking to verify data integrity.
* **PC Visualization by Python:** Displays real-time RTA spectrum waves, a waterfall spectrogram, and link telemetry.
* **Recording & Playback:** Captures audio on the PC and streams it back to the STM32 for playback through a **MAX98357** amplifier and mini speaker, using an **emulated I2S protocol** built with **Timer** and **SPI**.

---

## Project Structure

```text
stm32_miniProject/
├── firmware/          # STM32F103 CMake project (ADC, DMA, CRC, USART1, TIM, SPI)
│   ├── CMakeLists.txt
│   └── openocd.cfg
└── App_RTA_python/    # PyQt6 + PyQtGraph audio App
    ├── main.py
    ├── pyproject.toml
    ├── requirements.txt
    └── uv.lock
```

## Hardware Connections (STM32F103C8T6 Blue Pill)

| Peripheral | STM32 Pin | Notes |
| --- | --- | --- |
| Microphone (MAX4466) | `PA0` (`ADC1_IN0`) | Analog input sampled via `TIM3` + `DMA1_Channel1` |
| UART Data / Command (`USART1`) | `PA9` (TX), `PA10` (RX) | `921600 bps`, `8E1` |
| Emulated I2S (`MAX98357`) | `PA5` (BCLK), `PA7` (DIN), `PA8` (LRC), `PA12` (ETR) | `SPI1` + `TIM1` |
| User Button | `PB0` | Input pull-up (`EXTI0`) |
| Status LED | `PC13` | Onboard Blue Pill LED |


---

## Quick Start

```bash
git clone https://github.com/HuyNQct/stm32_miniProject.git
cd stm32_miniProject
```

### 1. Build & Flash STM32 Firmware (`firmware/`)

#### Prerequisites
* **Arm GNU Toolchain** (`arm-none-eabi-gcc`)
* **CMake** (>= 3.20) & **Ninja** (or Make)
* **OpenOCD** (>= 0.12 for `transport select swd` in `firmware/openocd.cfg`)

On **Windows** (PowerShell):
```powershell
winget install --id Arm.GnuArmEmbeddedToolchain -e
winget install --id xpack-dev-tools.openocd-xpack -e
```




#### Option A: Build & Flash via Command Line
```bash
cmake -S firmware -B firmware/cmake-build-debug -G Ninja
cmake --build firmware/cmake-build-debug --target stm32_baremetal.elf
openocd -f firmware/openocd.cfg -c "program firmware/cmake-build-debug/stm32_baremetal.elf verify reset exit"
```

#### Option B: Build & Flash with CLion Run Button
1. Open the repository folder in **CLion** (CLion reads `firmware/CMakeLists.txt` via `.idea/misc.xml` or **Open** `firmware/CMakeLists.txt` as a CMake project).
2. Let CMake reload cleanly.
3. Open **Run → Edit Configurations… → `+` → OpenOCD Download & Run**:
   * **Target:** `stm32_baremetal.elf`
   * **Executable:** `stm32_baremetal.elf`
   * **Board config file:** `firmware/openocd.cfg`
   * **Reset:** `Run`
4. Connect ST-Link to the Blue Pill and click **Run** (`Shift+F10`).

---

### 2. Run the Python Desktop App (`App_RTA_python/`)

#### Prerequisites
* **Python >= 3.12**

#### Option A: Using `uv`
```bash
cd App_RTA_python
uv sync
uv run main.py
```

#### Option B: Using `venv` + `pip`
```bash
cd App_RTA_python
python -m venv .venv
```
Activate the virtual environment, then install dependencies and run:
* **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  pip install -r requirements.txt
  python main.py
  ```
* **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  pip install -r requirements.txt
  python main.py
  ```
