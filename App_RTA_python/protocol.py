from dataclasses import dataclass
from typing import Optional
import zlib
import numpy as np


@dataclass
class TelemetrySnapshot:
    win_samples: Optional[np.ndarray]
    env_peak: Optional[np.ndarray]
    env_rms: Optional[np.ndarray]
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
    tx_playing: bool = False
    tx_progress: float = 0.0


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


_BITREV_BYTES = bytes(int(f"{i:08b}"[::-1], 2) for i in range(256))

def stm32_hw_crc32(data_784b: bytes) -> int:
    swapped = np.frombuffer(data_784b, dtype='<u4').byteswap().tobytes()
    crc = zlib.crc32(swapped.translate(_BITREV_BYTES)) ^ 0xFFFFFFFF
    b = _BITREV_BYTES
    return (
            (b[crc & 0xFF] << 24)
            | (b[(crc >> 8) & 0xFF] << 16)
            | (b[(crc >> 16) & 0xFF] << 8)
            | b[(crc >> 24) & 0xFF]
    )


def unpack_12bit_samples(packed_bytes: bytes) -> np.ndarray:
    raw = np.frombuffer(packed_bytes, dtype=np.uint8).reshape(-1, 3).astype(np.uint16)
    s0 = raw[:, 0] | ((raw[:, 1] & 0x0F) << 8)
    s1 = (raw[:, 1] >> 4) | (raw[:, 2] << 4)
    samples = np.empty(raw.shape[0] * 2, dtype=np.uint16)
    samples[0::2] = s0
    samples[1::2] = s1
    return samples