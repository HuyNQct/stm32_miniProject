import time
import struct
import threading
from typing import Optional

import numpy as np
import serial
from PyQt6.QtCore import QThread, pyqtSignal

from config import (
    FRAME_SIZE, SAMPLES_PER_FRAME, WIN_SIZE, WAVEFORM_BARS,
    SYNC_BYTES, RTA_FLAG_STREAM_EN, RTA_FLAG_PARITY_ERR,
    I2S_MAGIC_PLAY, I2S_BYTE_RATE, I2S_CHUNK_BYTES, I2S_LEAD_BYTES, I2S_TAIL_WAIT_SEC,
)
from protocol import TelemetrySnapshot, stm32_hw_crc32, unpack_12bit_samples
from dsp import ButterworthHPF2


class SerialWorker(QThread):
    status_msg = pyqtSignal(str)
    playback_state_changed = pyqtSignal(bool)
    playback_progress = pyqtSignal(float)

    def __init__(self):
        super().__init__()
        self._running = False
        self._sim_mode = False
        self._data_port_name = ""
        self._ser_data: Optional[serial.Serial] = None
        self._lock = threading.Lock()
        self._tx_lock = threading.Lock()

        self._tx_thread: Optional[threading.Thread] = None
        self._tx_stop_event = threading.Event()
        self._tx_playing = False
        self._tx_progress = 0.0
        self._need_rx_resync = False

        self._stm32_rec_active = False
        self._stm32_rec_chunks: list[tuple[np.ndarray, int]] = []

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

    def configure(self, data_port: str, cmd_port: str = "", sim_mode: bool = False) -> None:
        del cmd_port  # Hợp nhất TX/RX trên 1 cổng USART1 duy nhất
        self._data_port_name = data_port
        self._sim_mode = sim_mode

    def is_tx_playing(self) -> bool:
        with self._lock:
            return self._tx_playing

    def set_stm32_recording(self, active: bool) -> None:
        with self._lock:
            self._stm32_rec_active = bool(active)
            self._stm32_rec_chunks.clear()

    def drain_stm32_recording(self) -> list[tuple[np.ndarray, int]]:
        with self._lock:
            if not self._stm32_rec_chunks:
                return []
            out = self._stm32_rec_chunks
            self._stm32_rec_chunks = []
            return out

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
            if self._stm32_rec_active and len(self._stm32_rec_chunks) < 256:
                self._stm32_rec_chunks.append((ac_clean.astype(np.float32) * (1.0 / 2048.0), fs))

    def send_command(self, cmd_char: str) -> None:
        if self.is_tx_playing():
            self.status_msg.emit("Đang phát âm thanh I2S — tạm khóa lệnh cấu hình USART1.")
            return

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

        if self._ser_data and self._ser_data.is_open:
            try:
                with self._tx_lock:
                    self._ser_data.write(cmd_char.encode('ascii'))
                self.status_msg.emit(f"Đã gửi '{cmd_char}' -> {self._data_port_name} (USART1)")
            except Exception as e:
                self.status_msg.emit(f"Lỗi gửi lệnh USART1: {e}")
        else:
            self.status_msg.emit("Chưa kết nối cổng USART1 (921600 8-E-1)!")

    def play_audio_bytes(self, pcm_bytes: bytes) -> bool:
        if not self._running:
            self.status_msg.emit("Hãy kết nối cổng USART1 (hoặc bật Mô phỏng) trước khi phát.")
            return False

        even_len = len(pcm_bytes) & ~1
        if even_len < 2:
            self.status_msg.emit("Chưa có dữ liệu âm thanh để phát.")
            return False

        if self.is_tx_playing():
            self.stop_audio_playback()

        payload = pcm_bytes[:even_len]
        self._tx_stop_event.clear()
        with self._lock:
            self._tx_playing = True
            self._tx_progress = 0.0

        self.playback_progress.emit(0.0)
        self.playback_state_changed.emit(True)

        self._tx_thread = threading.Thread(
            target=self._tx_stream_worker,
            args=(payload,),
            daemon=True,
        )
        self._tx_thread.start()
        return True

    def stop_audio_playback(self) -> None:
        self._tx_stop_event.set()
        t = self._tx_thread
        if t is not None and t.is_alive() and threading.current_thread() is not t:
            t.join(timeout=0.6)
        self._tx_thread = None

    def _tx_stream_worker(self, payload: bytes) -> None:
        total = len(payload)
        aborted = False
        tx_error = None
        last_ui_emit = 0.0

        try:
            if not self._sim_mode:
                if not (self._ser_data and self._ser_data.is_open):
                    raise RuntimeError("Cổng USART1 đã đóng.")
                with self._tx_lock:
                    self._ser_data.write(I2S_MAGIC_PLAY)
                self.status_msg.emit(
                    f"Đang truyền I2S ({total / 1024.0:.1f} KB @ 35.16 kHz) -> {self._data_port_name}"
                )
            else:
                self.status_msg.emit(
                    f"[SIM] Đang mô phỏng phát I2S ({total / 1024.0:.1f} KB @ 35.16 kHz)..."
                )

            t0 = time.perf_counter()
            offset = 0
            mv = memoryview(payload)

            while offset < total and self._running and not self._tx_stop_event.is_set():
                now = time.perf_counter()
                allowed = I2S_LEAD_BYTES + int((now - t0) * I2S_BYTE_RATE)

                if offset < allowed:
                    while offset < total and offset < allowed and self._running and not self._tx_stop_event.is_set():
                        end = min(offset + I2S_CHUNK_BYTES, total)
                        chunk = mv[offset:end]
                        if not self._sim_mode:
                            with self._tx_lock:
                                self._ser_data.write(chunk)
                        offset = end

                    prog = float(offset) / float(total)
                    with self._lock:
                        self._tx_progress = prog
                    if (now - last_ui_emit) >= 0.03:
                        self.playback_progress.emit(prog)
                        last_ui_emit = now
                else:
                    # Chờ theo tốc độ tiêu thụ của TIM1+SPI1 (70,312.5 B/s) để không tràn ring buffer 4096 B
                    next_time = t0 + max(0.0, float(offset - I2S_LEAD_BYTES) / I2S_BYTE_RATE)
                    wait_s = min(0.005, max(0.0005, next_time - now))
                    time.sleep(wait_s)

            aborted = self._tx_stop_event.is_set() or (not self._running)

            if not self._sim_mode and self._running:
                try:
                    with self._tx_lock:
                        if self._ser_data and self._ser_data.is_open:
                            self._ser_data.flush()
                except Exception:
                    pass
                # Chờ firmware chạm PLAY_IDLE_TIMEOUT (150 ms) để tự ngắt I2S và mở lại TIM3/ADC
                time.sleep(I2S_TAIL_WAIT_SEC)

        except Exception as e:
            tx_error = str(e)
        finally:
            with self._lock:
                self._tx_playing = False
                self._tx_progress = 0.0
                self._last_seq = None
                self._need_rx_resync = True
            self.playback_progress.emit(0.0)
            self.playback_state_changed.emit(False)

            if tx_error:
                self.status_msg.emit(f"Lỗi truyền âm thanh I2S: {tx_error}")
            elif aborted:
                self.status_msg.emit("Đã dừng phát I2S — STM32 quay lại thu phổ RTA.")
            else:
                prefix = "[SIM] " if self._sim_mode else ""
                self.status_msg.emit(f"{prefix}Phát I2S hoàn tất — STM32 đã khôi phục thu phổ RTA.")

    def stop(self) -> None:
        self._running = False
        self._tx_stop_event.set()
        self.stop_audio_playback()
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
            self._tx_playing = False
            self._tx_progress = 0.0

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
                timeout=0.004,
                write_timeout=1.0,
            )
            self._ser_data.baudrate = 921600
            if hasattr(self._ser_data, "set_buffer_size"):
                try:
                    self._ser_data.set_buffer_size(rx_size=65536, tx_size=16384)
                except Exception:
                    pass
            self._ser_data.reset_input_buffer()
        except Exception as e:
            self.status_msg.emit(f"Lỗi mở USART1 ({self._data_port_name}): {e}")
            self._running = False
            return

        self.status_msg.emit(f"Đang thu: {self._data_port_name} @ 921600 8-E-1")

        buf = bytearray()
        t_stat = time.perf_counter()
        frames_in_sec = 0
        bytes_in_sec = 0

        try:
            while self._running:
                if self._need_rx_resync:
                    with self._lock:
                        self._need_rx_resync = False
                        self._last_seq = None
                    buf.clear()
                    try:
                        self._ser_data.reset_input_buffer()
                    except Exception:
                        pass

                waiting = self._ser_data.in_waiting
                read_sz = min(waiting, 32768) if waiting > 0 else 1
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
                        # Rút ngay buffer OS nếu đang tích tụ khi xử lý nhiều khung liên tiếp
                        more = self._ser_data.in_waiting
                        if more >= 512:
                            extra = self._ser_data.read(min(more, 32768))
                            if extra:
                                buf.extend(extra)
                                bytes_in_sec += len(extra)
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
            self._tx_stop_event.set()
            if self._ser_data and self._ser_data.is_open:
                self._ser_data.close()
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
                tx_playing = self._tx_playing

            if tx_playing or not (flags & RTA_FLAG_STREAM_EN):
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

    def get_snapshot(self, last_frame_id: int = -1) -> TelemetrySnapshot:
        with self._lock:
            has_new_frame = self._has_data and (self.good_frames != last_frame_id)
            return TelemetrySnapshot(
                win_samples=self._ring_buf.copy() if has_new_frame else None,
                env_peak=self._env_peak.copy() if has_new_frame else None,
                env_rms=self._env_rms.copy() if has_new_frame else None,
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
                tx_playing=self._tx_playing,
                tx_progress=self._tx_progress,
            )