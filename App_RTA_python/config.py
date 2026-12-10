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
    (246, 250, 253, 255),
    (207, 234, 251, 255),
    (56, 189, 248, 255),
    (13, 148, 136, 255),
    (245, 158, 11, 255),
    (234, 88, 12, 255),
    (185, 28, 28, 255),
]

PALETTE = {
    "bg": "#EFF5F9",
    "surface": "#FFFFFF",
    "surface_solid": "#FFFFFF",
    "surface_alt": "#F1F6FA",
    "surface_hover": "#E6EFF6",
    "well": "#F8FBFD",
    "hairline": "#D2DFEA",
    "border_strong": "#BCCCD8",
    "ink": "#12212B",
    "muted": "#4F6270",
    "dim": "#7B8E9C",
    "accent": "#0A7A8F",
    "accent_hover": "#086678",
    "accent_soft": "#E1F3F7",
    "accent_ink": "#FFFFFF",
    "trace": "#0284C7",
    "peak": "#D97706",
    "ok": "#15803D",
    "ok_bg": "#E7F7EE",
    "ok_bd": "#A7DEC0",
    "warn": "#B45309",
    "warn_bg": "#FEF3DC",
    "warn_bd": "#F3CE85",
    "err": "#DC2626",
    "err_bg": "#FEECEC",
    "err_bd": "#F4B4B4",
}

FONT_UI = "-apple-system, 'SF Pro Text', 'Inter', 'Segoe UI', sans-serif"
FONT_MONO = "'SF Mono', 'JetBrains Mono', 'IBM Plex Mono', 'Menlo', monospace"

LIGHT_QSS = f"""
QMainWindow {{
    background-color: {PALETTE["bg"]};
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

QFrame#TopBar {{
    background-color: {PALETTE["surface"]};
    border: 1px solid {PALETTE["hairline"]};
    border-radius: 10px;
}}

QFrame#Card {{
    background-color: {PALETTE["surface"]};
    border: 1px solid {PALETTE["hairline"]};
    border-radius: 10px;
}}

QFrame#Hairline {{
    background-color: {PALETTE["hairline"]};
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
    background-color: {PALETTE["well"]};
    border: 1px solid {PALETTE["hairline"]};
    border-radius: 5px;
    padding: 0px 8px;
    min-height: 24px;
    max-height: 24px;
    color: {PALETTE["ink"]};
    font-family: {FONT_MONO};
    font-size: 12px;
    font-weight: 500;
}}

QTabWidget::pane {{
    border: 1px solid {PALETTE["hairline"]};
    background-color: {PALETTE["surface"]};
    border-radius: 10px;
    top: -1px;
}}

QTabBar {{
    background: transparent;
}}

QTabBar::tab {{
    background-color: #F2F7FB;
    color: {PALETTE["muted"]};
    padding: 7px 10px;
    margin-right: 3px;
    margin-bottom: 1px;
    border: 1px solid #DDE7F0;
    border-top-left-radius: 7px;
    border-top-right-radius: 7px;
    border-bottom: 2px solid transparent;
    font-size: 12px;
    font-weight: 500;
}}

QTabBar::tab:hover {{
    color: {PALETTE["ink"]};
    background-color: #FFFFFF;
}}

QTabBar::tab:selected {{
    color: {PALETTE["ink"]};
    background-color: {PALETTE["surface"]};
    border-color: {PALETTE["hairline"]};
    border-bottom: 2px solid {PALETTE["accent"]};
    font-weight: 600;
}}

QPushButton {{
    background-color: {PALETTE["surface_solid"]};
    color: {PALETTE["ink"]};
    border: 1px solid {PALETTE["border_strong"]};
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 13px;
    font-weight: 500;
}}

QPushButton:hover {{
    background-color: {PALETTE["surface_hover"]};
    border-color: {PALETTE["accent"]};
}}

QPushButton:pressed {{
    background-color: {PALETTE["accent_soft"]};
}}

QPushButton:disabled {{
    background-color: {PALETTE["surface_alt"]};
    color: {PALETTE["dim"]};
    border-color: {PALETTE["hairline"]};
}}

QPushButton#PrimaryBtn {{
    background-color: {PALETTE["accent"]};
    border: 1px solid {PALETTE["accent"]};
    color: {PALETTE["accent_ink"]};
    font-weight: 600;
}}

QPushButton#PrimaryBtn:hover {{
    background-color: {PALETTE["accent_hover"]};
    border-color: {PALETTE["accent_hover"]};
}}

QPushButton#PrimaryBtn:disabled {{
    background-color: {PALETTE["surface_alt"]};
    border-color: {PALETTE["hairline"]};
    color: {PALETTE["dim"]};
}}

QPushButton#DangerBtn {{
    background-color: {PALETTE["err_bg"]};
    border: 1px solid {PALETTE["err_bd"]};
    color: #B91C1C;
}}

QPushButton#DangerBtn:hover {{
    background-color: #FCDADA;
    border-color: {PALETTE["err"]};
    color: #991B1B;
}}

QPushButton#CompactBtn {{
    padding: 0px 10px;
    min-height: 24px;
    max-height: 24px;
    font-size: 12px;
    border-radius: 5px;
}}

QPushButton[active="true"] {{
    background-color: {PALETTE["accent_soft"]};
    border: 1px solid {PALETTE["accent"]};
    color: {PALETTE["accent"]};
    font-weight: 600;
}}

QComboBox {{
    background-color: {PALETTE["surface_solid"]};
    color: {PALETTE["ink"]};
    border: 1px solid {PALETTE["border_strong"]};
    border-radius: 6px;
    padding: 6px 10px;
    font-family: {FONT_MONO};
    font-size: 12px;
}}

QComboBox:hover, QComboBox:focus {{
    border-color: {PALETTE["accent"]};
}}

QComboBox::drop-down {{
    border: none;
    width: 22px;
}}

QComboBox QAbstractItemView {{
    background-color: {PALETTE["surface_solid"]};
    color: {PALETTE["ink"]};
    border: 1px solid {PALETTE["border_strong"]};
    selection-background-color: {PALETTE["accent_soft"]};
    selection-color: {PALETTE["accent"]};
    outline: 0;
}}

QSlider::groove:horizontal {{
    border: none;
    height: 4px;
    background-color: #DCE6EE;
    border-radius: 2px;
}}

QSlider::sub-page:horizontal {{
    background-color: {PALETTE["accent"]};
    border-radius: 2px;
}}

QSlider::add-page:horizontal {{
    background-color: #DCE6EE;
    border-radius: 2px;
}}

QSlider::handle:horizontal {{
    background-color: {PALETTE["surface_solid"]};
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
    border: 1px solid {PALETTE["border_strong"]};
    background-color: {PALETTE["surface_solid"]};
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