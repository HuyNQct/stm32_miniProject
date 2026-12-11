import numpy as np

FRAME_SIZE          = 788
SAMPLES_PER_FRAME   = 512
SYNC_BYTES          = b'\xaa\x55'

RTA_FLAG_STREAM_EN  = (1 << 0)
RTA_FLAG_PARITY_ERR = (1 << 1)

# --- Giao thức phát I2S giả lập (TIM1 + SPI1: 72 MHz / 64 / 32 = 35156.25 Hz) ---
I2S_MAGIC_PLAY      = b'PLAY'
I2S_SAMPLE_RATE     = 72_000_000.0 / 64.0 / 32.0  # 35156.25 Hz
I2S_BYTE_RATE       = I2S_SAMPLE_RATE * 2.0       # 70312.5 B/s (16-bit mono PCM)
I2S_CHUNK_BYTES     = 512                         # 256 samples = 7.28 ms/chunk
I2S_LEAD_BYTES      = 1536                        # ~21.8 ms lead trong RX buffer 4096 B
I2S_TAIL_WAIT_SEC   = 0.18                        # > PLAY_IDLE_TIMEOUT (150 ms)

WIN_SIZE            = 4096
FFT_SIZE            = 8192
N_LOG_BINS          = 640
WATERFALL_ROWS      = 200
WAVEFORM_BARS       = 220

LOG_FREQS = np.geomspace(20.0, 20000.0, N_LOG_BINS)
MAJOR_TICK_FREQS = [20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000]
GRID_LINES_FREQS = [
    20, 30, 40, 50, 60, 70, 80, 90,
    100, 200, 300, 400, 500, 600, 700, 800, 900,
    1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000,
    10000, 20000
]

SPECTROID_POS = [0.0, 0.16, 0.36, 0.56, 0.76, 0.90, 1.0]
SPECTROID_COLORS = [
    (229, 235, 240, 255),
    (189, 217, 236, 255),
    (56, 156, 214, 255),
    (14, 127, 120, 255),
    (217, 130, 18, 255),
    (201, 75, 20, 255),
    (153, 27, 27, 255),
]

# Bảng màu Nordic Mineral (dịu mắt, 92% trung tính mờ, 1 điểm nhấn slate-teal, không chói trắng)
PALETTE = {
    "bg": "#DFE5EC",
    "surface": "#ECEFF3",
    "surface_solid": "#E9EEF3",
    "surface_alt": "#E0E6ED",
    "surface_hover": "#D5DEE8",
    "well": "#E5EBF0",
    "hairline": "#CBD4DE",
    "border_strong": "#B6C3D0",
    "ink": "#1B242C",
    "muted": "#4E5D6B",
    "dim": "#728190",
    "accent": "#0E6E7D",
    "accent_hover": "#0A5A67",
    "accent_soft": "#D5E7EB",
    "accent_ink": "#F2F6F8",
    "trace": "#0B749B",
    "peak": "#C2690A",
    "ok": "#166534",
    "ok_bg": "#DCECE2",
    "ok_bd": "#A5CCB4",
    "warn": "#9A4D09",
    "warn_bg": "#F1E6D2",
    "warn_bd": "#D8BC8E",
    "err": "#B42323",
    "err_bg": "#F0DFDF",
    "err_bd": "#D6B0B0",
}

FONT_UI = "'.AppleSystemUIFont', 'Helvetica Neue', 'Segoe UI', 'Ubuntu', sans-serif"
FONT_MONO = "'Menlo', 'Consolas', 'DejaVu Sans Mono', 'Courier New', monospace"

LIGHT_QSS = f"""
QMainWindow {{
    background-color: transparent;
    color: {PALETTE["ink"]};
    font-family: {FONT_UI};
    font-size: 13px;
}}

QWidget {{
    background-color: transparent;
    color: {PALETTE["ink"]};
    font-family: {FONT_UI};
    font-size: 13px;
}}

/* Thanh trên & khung chính kiểu Liquid Glass sương lạnh: trong mờ nhìn thấu kính nền, viền khúc xạ dịu mắt */
QFrame#TopBar {{
    background-color: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(238, 244, 249, 198),
        stop:0.5 rgba(229, 236, 244, 184),
        stop:1 rgba(220, 230, 240, 178)
    );
    border: 1px solid rgba(176, 194, 210, 175);
    border-top: 1px solid rgba(255, 255, 255, 185);
    border-bottom: 1px solid rgba(146, 166, 186, 165);
    border-radius: 13px;
}}

QFrame#Card {{
    background-color: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(238, 243, 248, 214),
        stop:0.25 rgba(232, 238, 244, 206),
        stop:1 rgba(225, 233, 241, 202)
    );
    border: 1px solid rgba(178, 195, 210, 178);
    border-top: 1px solid rgba(255, 255, 255, 180);
    border-bottom: 1px solid rgba(148, 168, 186, 165);
    border-radius: 13px;
}}

QFrame#GlassPane {{
    background-color: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(238, 244, 249, 196),
        stop:0.45 rgba(230, 237, 244, 182),
        stop:1 rgba(222, 231, 240, 176)
    );
    border: 1px solid rgba(176, 194, 210, 175);
    border-top: 1px solid rgba(255, 255, 255, 185);
    border-bottom: 1px solid rgba(146, 166, 186, 165);
    border-radius: 13px;
}}

QFrame#Hairline {{
    background-color: rgba(152, 172, 190, 130);
    border: none;
    max-height: 1px;
    min-height: 1px;
}}

QLabel {{
    background: transparent;
}}

QLabel#BrandTitle {{
    color: {PALETTE["ink"]};
    font-size: 14px;
    font-weight: 600;
    letter-spacing: -0.2px;
}}

QLabel#PanelTitle {{
    color: {PALETTE["ink"]};
    font-size: 13px;
    font-weight: 600;
    letter-spacing: -0.1px;
}}

QLabel#SectionTitle {{
    color: {PALETTE["muted"]};
    font-size: 12px;
    font-weight: 500;
}}

QLabel#MutedText {{
    color: {PALETTE["muted"]};
    font-size: 12px;
}}

QLabel#ReadoutChip {{
    background-color: rgba(226, 234, 242, 176);
    border: 1px solid rgba(174, 192, 208, 165);
    border-top: 1px solid rgba(255, 255, 255, 165);
    border-radius: 7px;
    padding: 0px 8px;
    min-height: 24px;
    max-height: 24px;
    color: {PALETTE["ink"]};
    font-family: {FONT_MONO};
    font-size: 12px;
    font-weight: 500;
}}

QComboBox {{
    background-color: rgba(235, 241, 247, 195);
    color: {PALETTE["ink"]};
    border: 1px solid rgba(164, 182, 198, 185);
    border-top: 1px solid rgba(255, 255, 255, 175);
    border-radius: 8px;
    padding: 6px 10px;
    font-family: {FONT_MONO};
    font-size: 12px;
}}

QComboBox:hover, QComboBox:focus {{
    background-color: rgba(240, 245, 250, 215);
    border-color: {PALETTE["accent"]};
}}

QComboBox::drop-down {{
    border: none;
    width: 22px;
}}

QComboBox QAbstractItemView {{
    background-color: rgba(235, 241, 247, 242);
    color: {PALETTE["ink"]};
    border: 1px solid {PALETTE["border_strong"]};
    selection-background-color: {PALETTE["accent_soft"]};
    selection-color: {PALETTE["accent_hover"]};
    outline: 0;
}}

QSlider::groove:horizontal {{
    border: none;
    height: 4px;
    background-color: rgba(172, 190, 206, 170);
    border-radius: 2px;
}}

QSlider::sub-page:horizontal {{
    background-color: {PALETTE["accent"]};
    border-radius: 2px;
}}

QSlider::add-page:horizontal {{
    background-color: rgba(172, 190, 206, 170);
    border-radius: 2px;
}}

QSlider::handle:horizontal {{
    background-color: #EDF2F7;
    border: 2px solid {PALETTE["accent"]};
    width: 12px;
    height: 12px;
    margin: -5px 0;
    border-radius: 8px;
}}

QSlider::handle:horizontal:hover {{
    background-color: {PALETTE["accent_soft"]};
}}

QCheckBox {{
    spacing: 8px;
    color: {PALETTE["ink"]};
    font-size: 13px;
}}

QCheckBox::indicator {{
    width: 15px;
    height: 15px;
    border-radius: 4px;
    border: 1px solid rgba(154, 174, 192, 200);
    background-color: rgba(234, 240, 246, 195);
}}

QCheckBox::indicator:hover {{
    border-color: {PALETTE["accent"]};
}}

QCheckBox::indicator:checked {{
    background-color: {PALETTE["accent"]};
    border-color: {PALETTE["accent"]};
}}
"""

APP_QSS = LIGHT_QSS
DARK_QSS = LIGHT_QSS