from dataclasses import dataclass
from typing import Optional
import numpy as np


@dataclass
class TelemetrySnapshot:
    win_samples: Optional[np.ndarray]
    env_peak: np.ndarray
    env_rms: np.ndarray
    dc_bias_raw: float
    latest_rms_dbfs: float
    fs_hz: int
    status_flags: int
    dma_overrun: int
    uptime_ms: int
    good_frames: int
    crc_err_frames: int
    lost_frames: int
    resync_bytes: int
    fps: float
    kbps: float


def _build_stm32_crc32_table() -> tuple[int, ...]:
    poly = 0x04C11DB7
    table: list[int] = []
    for i in range(256):
        c = i << 24
        for _ in range(8):
            c = ((c << 1) ^ poly) & 0xFFFFFFFF if (c & 0x80000000) else (c << 1) & 0xFFFFFFFF
        table.append(c)
    return tuple(table)


CRC32_TABLE = _build_stm32_crc32_table()


def stm32_hw_crc32(data_784b: bytes) -> int:
    """Tính CRC-32 chuẩn MPEG-2 khớp thanh ghi CRC->DR của STM32F103."""
    swapped = np.frombuffer(data_784b, dtype='<u4').byteswap().tobytes()
    crc = 0xFFFFFFFF
    table = CRC32_TABLE
    for b in swapped:
        crc = ((crc << 8) ^ table[((crc >> 24) ^ b) & 0xFF]) & 0xFFFFFFFF
    return crc


def unpack_12bit_samples(packed_bytes: bytes) -> np.ndarray:
    """Giải nén 768 byte thành 512 mẫu ADC 12-bit."""
    raw = np.frombuffer(packed_bytes, dtype=np.uint8).reshape(-1, 3).astype(np.uint16)
    s0 = raw[:, 0] | ((raw[:, 1] & 0x0F) << 8)
    s1 = (raw[:, 1] >> 4) | (raw[:, 2] << 4)
    samples = np.empty(raw.shape[0] * 2, dtype=np.uint16)
    samples[0::2] = s0
    samples[1::2] = s1
    return samples