import time
import struct
import threading
from typing import Optional

import numpy as np
import serial
from PyQt6.QtCore import QThread, pyqtSignal

from config import (
    FRAME_SIZE, SAMPLES_PER_FRAME, WIN_SIZE, WAVEFORM_BARS,
    SYNC_BYTES, RTA_FLAG_STREAM_EN, RTA_FLAG_PARITY_ERR
)
from protocol import TelemetrySnapshot, stm32_hw_crc32, unpack_12bit_samples
from dsp import ButterworthHPF2


class SerialWorker(QThread):
    status_msg = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self._running = False
        self._sim_mode = False
        self._data_port_name = ""
        self._cmd_port_name = ""
        self._ser_data: Optional[serial.Serial] = None
        self._ser_cmd: Optional[serial.Serial] = None
        self._lock = threading.Lock()

        self._hpf = ButterworthHPF2(fc=18.0)
        self._ring_buf = np.zeros(WIN_SIZE, dtype=np.float64)
        self._env_peak = np.zeros(WAVEFORM_BARS, dtype=np.float32)
        self._env_rms = np.zeros(WAVEFORM_BARS, dtype=np.float32)
        self._dc_bias_raw = 1550.0
        self._latest_rms_dbfs = -100.0
        self._has_data = False

        self.fs_hz = 40000
        self.status_flags = RTA_FLAG_STREAM_EN
        self.dma_overrun_cnt = 0
        self.uptime_ms = 0

        self.good_frames = 0
        self.crc_err_frames = 0
        self.lost_frames = 0
        self.resync_bytes = 0
        self.fps = 0.0
        self.kbps = 0.0
        self._last_seq: Optional[int] = None

    def configure(self, data_port: str, cmd_port: str, sim_mode: bool = False) -> None:
        self._data_port_name = data_port
        self._cmd_port_name = cmd_port
        self._sim_mode = sim_mode

    def reset_stats(self) -> None:
        with self._lock:
            self.good_frames = 0
            self.crc_err_frames = 0
            self.lost_frames = 0
            self.resync_bytes = 0
            self._last_seq = None

    def _push_samples(self, raw_samples: np.ndarray, fs: int) -> None:
        ac_clean, dc_est = self._hpf.process(raw_samples, fs)
        n = len(ac_clean)

        # Biên độ tuyến tính AC chuẩn hóa về [0.0, 1.0] (MAX9814 max swing ~ 0.61 thang ADC)
        peak_lin = float(np.max(np.abs(ac_clean))) / 2048.0
        rms_lin = float(np.sqrt(np.mean(ac_clean ** 2))) / 2048.0
        rms_db = 20.0 * np.log10(max(rms_lin, 1e-6))

        # Căn theo trần vật lý 0.62 của MAX9814, giảm nén gamma để không bị chạm nóc khi mở nhạc
        norm_peak = float(np.clip(max(0.0, peak_lin - 0.012) / 0.62, 0.0, 1.0) ** 0.85)
        norm_rms = float(np.clip(max(0.0, rms_lin - 0.008) / 0.58, 0.0, 1.0) ** 0.85)

        with self._lock:
            self._ring_buf[:-n] = self._ring_buf[n:]
            self._ring_buf[-n:] = ac_clean

            self._env_peak[:-1] = self._env_peak[1:]
            self._env_peak[-1] = norm_peak
            self._env_rms[:-1] = self._env_rms[1:]
            self._env_rms[-1] = norm_rms

            self._dc_bias_raw = dc_est
            self._latest_rms_dbfs = rms_db
            self._has_data = True
            
    def send_command(self, cmd_char: str) -> None:
        if self._sim_mode:
            with self._lock:
                if cmd_char == 'S':
                    self.status_flags ^= RTA_FLAG_STREAM_EN
                elif cmd_char == 'E':
                    self.status_flags ^= RTA_FLAG_PARITY_ERR
                elif cmd_char == '1':
                    self.fs_hz = 10000
                elif cmd_char == '2':
                    self.fs_hz = 20000
                elif cmd_char == '4':
                    self.fs_hz = 40000
            self.status_msg.emit(f"[SIM] Đã gửi lệnh '{cmd_char}'")
            return

        if self._ser_cmd and self._ser_cmd.is_open:
            try:
                self._ser_cmd.write(cmd_char.encode('ascii'))
                self.status_msg.emit(f"Đã gửi '{cmd_char}' -> {self._cmd_port_name}")
            except Exception as e:
                self.status_msg.emit(f"Lỗi gửi RX: {e}")
        else:
            self.status_msg.emit("Chưa kết nối cổng CMD (9600 bps)!")

    def stop(self) -> None:
        self._running = False
        self.wait(1000)

    def run(self) -> None:
        self._running = True
        self.reset_stats()
        self._hpf.reset()
        with self._lock:
            self._ring_buf.fill(0.0)
            self._env_peak.fill(0.0)
            self._env_rms.fill(0.0)
            self._has_data = False

        if self._sim_mode:
            self._run_simulation()
            return

        try:
            self._ser_data = serial.Serial(
                port=self._data_port_name,
                baudrate=115200,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_EVEN,
                stopbits=serial.STOPBITS_ONE,
                timeout=0.01
            )
            self._ser_data.baudrate = 921600
            self._ser_data.reset_input_buffer()
        except Exception as e:
            self.status_msg.emit(f"Lỗi mở DATA ({self._data_port_name}): {e}")
            self._running = False
            return

        if self._cmd_port_name and self._cmd_port_name != "(None)":
            if self._cmd_port_name == self._data_port_name:
                self.status_msg.emit("Cảnh báo: Không dùng chung 1 cổng cho DATA & CMD!")
                self._ser_cmd = None
            else:
                try:
                    self._ser_cmd = serial.Serial(
                        port=self._cmd_port_name,
                        baudrate=9600,
                        bytesize=serial.EIGHTBITS,
                        parity=serial.PARITY_NONE,
                        stopbits=serial.STOPBITS_ONE,
                        timeout=0.1
                    )
                except Exception as e:
                    self.status_msg.emit(f"Cảnh báo cổng CMD: {e}")
                    self._ser_cmd = None

        self.status_msg.emit(f"Đang thu: {self._data_port_name} @ 921600 8-E-1")

        buf = bytearray()
        t_stat = time.perf_counter()
        frames_in_sec = 0
        bytes_in_sec = 0

        try:
            while self._running:
                waiting = self._ser_data.in_waiting
                read_sz = min(max(waiting, FRAME_SIZE), 16384)
                chunk = self._ser_data.read(read_sz)
                if chunk:
                    buf.extend(chunk)
                    bytes_in_sec += len(chunk)

                while len(buf) >= FRAME_SIZE:
                    idx = buf.find(SYNC_BYTES)
                    if idx == -1:
                        dropped = len(buf) - 1
                        del buf[:-1]
                        with self._lock:
                            self.resync_bytes += dropped
                        break

                    if idx > 0:
                        del buf[:idx]
                        with self._lock:
                            self.resync_bytes += idx
                        if len(buf) < FRAME_SIZE:
                            break

                    frame = bytes(buf[:FRAME_SIZE])
                    _, seq_id, sample_cnt, fs_hz = struct.unpack_from('<HHHH', frame, 0)

                    if sample_cnt != SAMPLES_PER_FRAME or fs_hz not in (10000, 20000, 40000):
                        del buf[:2]
                        with self._lock:
                            self.resync_bytes += 2
                        continue

                    status_flag, dma_ovr, uptime_ms, rx_crc = struct.unpack_from('<HHII', frame, 776)
                    if stm32_hw_crc32(frame[:784]) == rx_crc:
                        samples = unpack_12bit_samples(frame[8:776])
                        self._push_samples(samples, int(fs_hz))
                        with self._lock:
                            if self._last_seq is not None:
                                diff = (seq_id - self._last_seq) & 0xFFFF
                                if diff > 1:
                                    self.lost_frames += (diff - 1)
                            self._last_seq = seq_id
                            self.good_frames += 1
                            self.fs_hz = int(fs_hz)
                            self.status_flags = int(status_flag)
                            self.dma_overrun_cnt = int(dma_ovr)
                            self.uptime_ms = int(uptime_ms)
                        frames_in_sec += 1
                        del buf[:FRAME_SIZE]
                    else:
                        with self._lock:
                            self.crc_err_frames += 1
                        del buf[:2]

                now = time.perf_counter()
                dt = now - t_stat
                if dt >= 0.5:
                    with self._lock:
                        self.fps = frames_in_sec / dt
                        self.kbps = (bytes_in_sec / 1024.0) / dt
                    frames_in_sec = 0
                    bytes_in_sec = 0
                    t_stat = now
        finally:
            if self._ser_data and self._ser_data.is_open:
                self._ser_data.close()
            if self._ser_cmd and self._ser_cmd.is_open:
                self._ser_cmd.close()
            self.status_msg.emit("Đã ngắt kết nối.")

    def _run_simulation(self) -> None:
        self.status_msg.emit("Chế độ MÔ PHỎNG (Spectroid Demo)")
        t0 = time.perf_counter()
        phase = 0.0
        while self._running:
            time.sleep(0.0128)
            with self._lock:
                fs = self.fs_hz
                flags = self.status_flags

            if not (flags & RTA_FLAG_STREAM_EN):
                with self._lock:
                    self.fps = 0.0
                    self.kbps = 0.0
                continue

            if flags & RTA_FLAG_PARITY_ERR:
                with self._lock:
                    self.crc_err_frames += 1
                    self.uptime_ms = int((time.perf_counter() - t0) * 1000)
                continue

            t = (np.arange(SAMPLES_PER_FRAME) + phase) / fs
            phase += SAMPLES_PER_FRAME
            elapsed = time.perf_counter() - t0
            pulse = 0.45 + 0.55 * max(0.0, np.sin(2.0 * np.pi * 1.4 * elapsed))
            sweep = 500.0 + 350.0 * np.sin(2.0 * np.pi * 0.25 * elapsed)
            sig = (
                1550.0
                + pulse * 320.0 * np.sin(2.0 * np.pi * 110.0 * t)
                + pulse * 260.0 * np.sin(2.0 * np.pi * 504.0 * t)
                + 180.0 * np.sin(2.0 * np.pi * sweep * t)
                + 95.0 * np.sin(2.0 * np.pi * (sweep * 2.0) * t)
                + 60.0 * np.sin(2.0 * np.pi * 4200.0 * t)
                + np.random.normal(0.0, 5.0, SAMPLES_PER_FRAME)
            )
            self._push_samples(np.clip(sig, 0, 4095).astype(np.uint16), fs)

            with self._lock:
                self.good_frames += 1
                self.uptime_ms = int(elapsed * 1000)
                self.fps = fs / SAMPLES_PER_FRAME
                self.kbps = (self.fps * FRAME_SIZE) / 1024.0

    def get_snapshot(self) -> TelemetrySnapshot:
        with self._lock:
            return TelemetrySnapshot(
                win_samples=self._ring_buf.copy() if self._has_data else None,
                env_peak=self._env_peak.copy(),
                env_rms=self._env_rms.copy(),
                dc_bias_raw=self._dc_bias_raw,
                latest_rms_dbfs=self._latest_rms_dbfs,
                fs_hz=self.fs_hz,
                status_flags=self.status_flags,
                dma_overrun=self.dma_overrun_cnt,
                uptime_ms=self.uptime_ms,
                good_frames=self.good_frames,
                crc_err_frames=self.crc_err_frames,
                lost_frames=self.lost_frames,
                resync_bytes=self.resync_bytes,
                fps=self.fps,
                kbps=self.kbps,
            )