import wave
import numpy as np
from PyQt6.QtCore import QObject, QTimer, QBuffer, QIODevice, pyqtSignal
from PyQt6.QtMultimedia import (
    QAudio,
    QAudioFormat,
    QAudioSink,
    QAudioSource,
    QMediaDevices,
)

from config import I2S_SAMPLE_RATE

MAX_RECORD_SECONDS = 60.0
MAX_RECORD_SAMPLES = int(I2S_SAMPLE_RATE * MAX_RECORD_SECONDS)


def _resample_to_i2s(samples_f32: np.ndarray, src_rate: float) -> np.ndarray:
    """Resample mảng float32 [-1.0, 1.0] về đúng tần số I2S (35156.25 Hz)."""
    n_src = len(samples_f32)
    if n_src == 0:
        return np.zeros(0, dtype=np.float32)
    if abs(src_rate - I2S_SAMPLE_RATE) < 2.0:
        return samples_f32
    n_dst = max(1, int(round(n_src * (I2S_SAMPLE_RATE / float(src_rate)))))
    x_old = np.linspace(0.0, n_src - 1.0, n_src, dtype=np.float64)
    x_new = np.linspace(0.0, n_src - 1.0, n_dst, dtype=np.float64)
    return np.interp(x_new, x_old, samples_f32).astype(np.float32)


def _decode_pcm_bytes(raw: bytes, fmt: QAudioFormat) -> np.ndarray:
    """Giải mã buffer QAudioFormat thành mono float32 trong [-1.0, 1.0]."""
    sfmt = fmt.sampleFormat()
    ch = max(1, fmt.channelCount())

    if sfmt == QAudioFormat.SampleFormat.Int16:
        arr = np.frombuffer(raw, dtype='<i2').astype(np.float32) / 32768.0
    elif sfmt == QAudioFormat.SampleFormat.Int32:
        arr = np.frombuffer(raw, dtype='<i4').astype(np.float32) / 2147483648.0
    elif sfmt == QAudioFormat.SampleFormat.Float:
        arr = np.frombuffer(raw, dtype='<f4').astype(np.float32)
    elif sfmt == QAudioFormat.SampleFormat.UInt8:
        arr = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    else:
        return np.zeros(0, dtype=np.float32)

    if ch > 1:
        usable = (len(arr) // ch) * ch
        if usable == 0:
            return np.zeros(0, dtype=np.float32)
        arr = arr[:usable].reshape(-1, ch).mean(axis=1)
    return arr


class AudioRecorderEngine(QObject):
    """Quản lý thu âm Micro PC, mở/lưu WAV, nghe thử trên PC và xuất PCM 16-bit @ 35156.25 Hz."""

    level_changed = pyqtSignal(float, float)          # (rms_norm, peak_norm)
    clip_changed = pyqtSignal(float, int)             # (duration_sec, sample_count)
    recording_changed = pyqtSignal(bool)              # is_recording
    preview_changed = pyqtSignal(bool, float)         # (is_previewing, progress_0_to_1)
    status_msg = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pcm = np.zeros(0, dtype=np.int16)
        self._rec_buf = np.empty(MAX_RECORD_SAMPLES, dtype=np.int16)
        self._rec_samples = 0

        self._audio_source: QAudioSource | None = None
        self._source_io: QIODevice | None = None
        self._rec_fmt = QAudioFormat()
        self._is_recording = False
        self._rec_source = "pc"
        self._input_gain = 1.0
        self._resamp_pos = 0.0
        self._resamp_prev = 0.0
        self._resamp_has_prev = False

        self._audio_sink: QAudioSink | None = None
        self._preview_buf: QBuffer | None = None
        self._preview_bytes = b""
        self._is_previewing = False

        self._preview_timer = QTimer(self)
        self._preview_timer.setInterval(30)
        self._preview_timer.timeout.connect(self._on_preview_tick)

    @staticmethod
    def list_input_devices() -> list[str]:
        return [d.description() for d in QMediaDevices.audioInputs()]

    def is_recording(self) -> bool:
        return self._is_recording

    def is_stm32_recording(self) -> bool:
        return self._is_recording and self._rec_source == "stm32"

    def is_previewing(self) -> bool:
        return self._is_previewing

    def has_audio(self) -> bool:
        return len(self._pcm) > 0

    def sample_count(self) -> int:
        return int(len(self._pcm))

    def duration_sec(self) -> float:
        return float(len(self._pcm)) / I2S_SAMPLE_RATE

    def set_input_gain(self, gain: float) -> None:
        self._input_gain = max(0.25, min(20.0, float(gain)))

    def start_stm32_recording(self) -> bool:
        if self._is_recording:
            return False
        self.stop_pc_preview()
        self._rec_source = "stm32"
        self._rec_samples = 0
        self._reset_resampler()
        self._pcm = np.zeros(0, dtype=np.int16)
        self._is_recording = True
        self.recording_changed.emit(True)
        self.clip_changed.emit(0.0, 0)
        self.status_msg.emit("Đang thu âm từ Module Micro STM32 (ADC PA0 -> I2S 35.16 kHz)...")
        return True

    def feed_stm32_audio(self, samples_f: np.ndarray, fs_hz: int) -> None:
        if not self._is_recording or self._rec_source != "stm32" or len(samples_f) == 0:
            return
        self._ingest_float_samples(samples_f, float(fs_hz))

    def start_recording(self, device_index: int = 0) -> bool:
        if self._is_recording:
            return False
        self.stop_pc_preview()

        devices = QMediaDevices.audioInputs()
        if not devices:
            self.status_msg.emit("Không tìm thấy thiết bị Micro trên máy tính.")
            return False

        idx = device_index if 0 <= device_index < len(devices) else 0
        dev = devices[idx]

        pref = dev.preferredFormat()
        fmt = QAudioFormat(pref)
        if fmt.sampleRate() <= 0:
            fmt.setSampleRate(48000)
        if fmt.channelCount() < 1:
            fmt.setChannelCount(1)
        if fmt.sampleFormat() == QAudioFormat.SampleFormat.Unknown:
            fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)

        self._rec_source = "pc"
        self._rec_samples = 0
        self._reset_resampler()
        self._pcm = np.zeros(0, dtype=np.int16)

        self._audio_source = QAudioSource(dev, fmt, self)
        actual_fmt = self._audio_source.format()
        if actual_fmt.isValid() and actual_fmt.sampleRate() > 0:
            fmt = actual_fmt
        self._rec_fmt = fmt
        self._audio_source.setBufferSize(16384)
        self._source_io = self._audio_source.start()
        if self._source_io is None or self._audio_source.error() != QAudio.Error.NoError:
            self.status_msg.emit(f"Không thể mở Micro ({dev.description()}).")
            self._cleanup_source()
            return False

        self._is_recording = True
        self._source_io.readyRead.connect(self._on_audio_ready)
        self.recording_changed.emit(True)
        self.clip_changed.emit(0.0, 0)
        self.status_msg.emit(
            f"Đang thu âm: {dev.description()} ({fmt.sampleRate()} Hz -> I2S 35.16 kHz)"
        )
        return True

    def stop_recording(self) -> None:
        if not self._is_recording:
            return
        if self._rec_source == "pc":
            self._on_audio_ready()
            self._cleanup_source()
        self._is_recording = False

        if self._rec_samples > 0:
            self._pcm = self._rec_buf[:self._rec_samples].copy()
        else:
            self._pcm = np.zeros(0, dtype=np.int16)

        self.level_changed.emit(0.0, 0.0)
        self.recording_changed.emit(False)
        self.clip_changed.emit(self.duration_sec(), len(self._pcm))
        if len(self._pcm) > 0:
            self.status_msg.emit(
                f"Đã ghi {self.duration_sec():.2f}s ({len(self._pcm) * 2 / 1024.0:.1f} KB PCM)."
            )
        else:
            self.status_msg.emit("Bản thu trống (chưa nhận được dữ liệu từ Micro).")

    def _cleanup_source(self) -> None:
        if self._source_io is not None:
            try:
                self._source_io.readyRead.disconnect(self._on_audio_ready)
            except Exception:
                pass
            self._source_io = None
        if self._audio_source is not None:
            self._audio_source.stop()
            self._audio_source.deleteLater()
            self._audio_source = None

    def _reset_resampler(self) -> None:
        self._resamp_pos = 0.0
        self._resamp_prev = 0.0
        self._resamp_has_prev = False

    def _resample_stream_chunk(self, samples_f: np.ndarray, src_rate: float) -> np.ndarray:
        """Resample liên tục giữ nguyên pha giữa các gói nhỏ (tránh tiếng tách/rè ở biên gói)."""
        n = len(samples_f)
        if n == 0:
            return np.zeros(0, dtype=np.float32)
        if abs(src_rate - I2S_SAMPLE_RATE) < 2.0:
            self._resamp_prev = float(samples_f[-1])
            self._resamp_has_prev = True
            self._resamp_pos = 0.0
            return samples_f

        step = float(src_rate) / I2S_SAMPLE_RATE
        if self._resamp_has_prev:
            ext = np.empty(n + 1, dtype=np.float32)
            ext[0] = self._resamp_prev
            ext[1:] = samples_f
            pos = self._resamp_pos + 1.0
            limit = float(n)
        else:
            ext = samples_f
            pos = self._resamp_pos
            limit = float(n - 1)

        if pos > limit:
            self._resamp_pos -= float(n)
            self._resamp_prev = float(samples_f[-1])
            self._resamp_has_prev = True
            return np.zeros(0, dtype=np.float32)

        count = int(np.floor((limit - pos) / step)) + 1
        idx = pos + np.arange(count, dtype=np.float64) * step
        i0 = np.floor(idx).astype(np.int64)
        frac = (idx - i0).astype(np.float32)
        i1 = np.minimum(i0 + 1, len(ext) - 1)
        out = ext[i0] + frac * (ext[i1] - ext[i0])

        next_pos = pos + count * step
        self._resamp_pos = (next_pos - 1.0 - float(n)) if self._resamp_has_prev else (next_pos - float(n))
        self._resamp_prev = float(samples_f[-1])
        self._resamp_has_prev = True
        return out

    def _ingest_float_samples(self, samples_f: np.ndarray, src_rate: float) -> None:
        if abs(src_rate - I2S_SAMPLE_RATE) >= 2.0:
            samples_f = self._resample_stream_chunk(samples_f, src_rate)
            if len(samples_f) == 0:
                return

        if abs(self._input_gain - 1.0) >= 1e-3:
            samples_f = np.clip(samples_f * self._input_gain, -1.0, 1.0)

        rms = float(np.sqrt(np.mean(samples_f ** 2)))
        peak = float(np.max(np.abs(samples_f)))
        self.level_changed.emit(min(1.0, rms * 2.4), min(1.0, peak))

        pcm_chunk = np.clip(np.round(samples_f * 32767.0), -32768.0, 32767.0).astype(np.int16)
        remaining = MAX_RECORD_SAMPLES - self._rec_samples
        if remaining <= 0:
            self.stop_recording()
            self.status_msg.emit(f"Đã đạt giới hạn thu tối đa {int(MAX_RECORD_SECONDS)} giây.")
            return

        if len(pcm_chunk) > remaining:
            pcm_chunk = pcm_chunk[:remaining]
        n_chunk = len(pcm_chunk)
        if n_chunk > 0:
            self._rec_buf[self._rec_samples : self._rec_samples + n_chunk] = pcm_chunk
            self._rec_samples += n_chunk
            self.clip_changed.emit(self._rec_samples / I2S_SAMPLE_RATE, self._rec_samples)

    def _on_audio_ready(self) -> None:
        if self._source_io is None or not self._is_recording or self._rec_source != "pc":
            return
        raw = bytes(self._source_io.readAll())
        if not raw:
            return

        samples_f = _decode_pcm_bytes(raw, self._rec_fmt)
        if len(samples_f) == 0:
            return
        self._ingest_float_samples(samples_f, float(self._rec_fmt.sampleRate()))

    def clear(self) -> None:
        self.stop_recording()
        self.stop_pc_preview()
        self._pcm = np.zeros(0, dtype=np.int16)
        self._rec_samples = 0
        self.level_changed.emit(0.0, 0.0)
        self.clip_changed.emit(0.0, 0)

    def generate_test_tone(self, freq_hz: float = 440.0, duration_s: float = 1.5) -> None:
        self.stop_recording()
        self.stop_pc_preview()
        n = int(round(I2S_SAMPLE_RATE * duration_s))
        t = np.arange(n, dtype=np.float64) / I2S_SAMPLE_RATE
        # Soft fade in/out 25 ms để loa không bị tiếng tách ở đầu/cuối
        fade_n = min(n // 4, int(I2S_SAMPLE_RATE * 0.025))
        env = np.ones(n, dtype=np.float64)
        if fade_n > 0:
            env[:fade_n] = np.linspace(0.0, 1.0, fade_n)
            env[-fade_n:] = np.linspace(1.0, 0.0, fade_n)
        wave_sig = 0.45 * env * np.sin(2.0 * np.pi * freq_hz * t)
        self._pcm = np.clip(np.round(wave_sig * 32767.0), -32768.0, 32767.0).astype(np.int16)
        self.clip_changed.emit(self.duration_sec(), len(self._pcm))
        self.status_msg.emit(f"Đã tạo âm thử {int(freq_hz)} Hz ({duration_s:.1f}s).")

    def load_wav(self, path: str) -> bool:
        self.stop_recording()
        self.stop_pc_preview()
        try:
            with wave.open(path, "rb") as wf:
                n_ch = wf.getnchannels()
                sampwidth = wf.getsampwidth()
                framerate = wf.getframerate()
                n_frames = wf.getnframes()
                raw = wf.readframes(n_frames)
        except Exception as e:
            self.status_msg.emit(f"Lỗi đọc WAV: {e}")
            return False

        if sampwidth == 1:
            arr = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
        elif sampwidth == 2:
            arr = np.frombuffer(raw, dtype='<i2').astype(np.float32) / 32768.0
        elif sampwidth == 3:
            b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
            vals = (
                b[:, 0].astype(np.int32)
                | (b[:, 1].astype(np.int32) << 8)
                | (b[:, 2].astype(np.int32) << 16)
            )
            vals = np.where(vals & 0x800000, vals - 0x1000000, vals)
            arr = vals.astype(np.float32) / 8388608.0
        elif sampwidth == 4:
            arr = np.frombuffer(raw, dtype='<i4').astype(np.float32) / 2147483648.0
        else:
            self.status_msg.emit(f"Không hỗ trợ WAV {sampwidth * 8}-bit.")
            return False

        if n_ch > 1:
            usable = (len(arr) // n_ch) * n_ch
            arr = arr[:usable].reshape(-1, n_ch).mean(axis=1)

        arr = _resample_to_i2s(arr, float(framerate))
        if len(arr) > MAX_RECORD_SAMPLES:
            arr = arr[:MAX_RECORD_SAMPLES]
        self._pcm = np.clip(np.round(arr * 32767.0), -32768.0, 32767.0).astype(np.int16)
        self.clip_changed.emit(self.duration_sec(), len(self._pcm))
        self.status_msg.emit(
            f"Đã nạp WAV ({framerate} Hz -> I2S 35.16 kHz, {self.duration_sec():.2f}s)."
        )
        return True

    def save_wav(self, path: str, gain: float = 1.0) -> bool:
        if len(self._pcm) == 0:
            return False
        try:
            pcm_bytes = self.get_playback_bytes(gain)
            with wave.open(path, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(int(round(I2S_SAMPLE_RATE)))
                wf.writeframes(pcm_bytes)
            self.status_msg.emit(f"Đã lưu bản thu: {path}")
            return True
        except Exception as e:
            self.status_msg.emit(f"Lỗi lưu WAV: {e}")
            return False

    def get_scaled_pcm(self, gain: float = 1.0) -> np.ndarray:
        if len(self._pcm) == 0:
            return np.zeros(0, dtype=np.int16)
        if abs(gain - 1.0) < 1e-3:
            return self._pcm
        scaled = self._pcm.astype(np.float32) * float(gain)
        return np.clip(np.round(scaled), -32768.0, 32767.0).astype(np.int16)

    def get_playback_bytes(self, gain: float = 1.0) -> bytes:
        pcm = self.get_scaled_pcm(gain)
        if len(pcm) == 0:
            return b""
        return pcm.astype('<i2', copy=False).tobytes()

    def get_envelope(self, n_bars: int = 120) -> tuple[np.ndarray, np.ndarray]:
        """Trả về (peak, rms) chuẩn hóa [0..1] cho widget xem trước dạng sóng."""
        if self._is_recording:
            src = self._rec_buf[:self._rec_samples]
        else:
            src = self._pcm

        total = len(src)
        if total == 0:
            return np.zeros(0, dtype=np.float32), np.zeros(0, dtype=np.float32)

        bars = min(n_bars, total)
        step = max(1, total // bars)
        usable = bars * step
        seg = src[:usable].reshape(bars, step).astype(np.float32) / 32768.0
        peak = np.max(np.abs(seg), axis=1)
        rms = np.sqrt(np.mean(seg ** 2, axis=1))
        return peak, rms

    def start_pc_preview(self, gain: float = 1.0) -> bool:
        if len(self._pcm) == 0 or self._is_recording:
            return False
        self.stop_pc_preview()

        out_dev = QMediaDevices.defaultAudioOutput()
        if out_dev.isNull():
            self.status_msg.emit("Không tìm thấy thiết bị phát âm thanh trên PC.")
            return False

        fmt = QAudioFormat()
        fmt.setSampleRate(int(round(I2S_SAMPLE_RATE)))
        fmt.setChannelCount(1)
        fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)

        if not out_dev.isFormatSupported(fmt):
            pref = out_dev.preferredFormat()
            out_rate = pref.sampleRate() if pref.sampleRate() > 0 else 44100
            pcm_f = self.get_scaled_pcm(gain).astype(np.float32) / 32768.0
            n_dst = max(1, int(round(len(pcm_f) * (out_rate / I2S_SAMPLE_RATE))))
            x_old = np.linspace(0.0, len(pcm_f) - 1.0, len(pcm_f), dtype=np.float64)
            x_new = np.linspace(0.0, len(pcm_f) - 1.0, n_dst, dtype=np.float64)
            resampled = np.interp(x_new, x_old, pcm_f)
            pcm_i16 = np.clip(np.round(resampled * 32767.0), -32768.0, 32767.0).astype('<i2')
            self._preview_bytes = pcm_i16.tobytes()
            fmt.setSampleRate(out_rate)
            fmt.setChannelCount(1)
            fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
        else:
            self._preview_bytes = self.get_playback_bytes(gain)

        self._preview_buf = QBuffer(self)
        self._preview_buf.setData(self._preview_bytes)
        self._preview_buf.open(QIODevice.OpenModeFlag.ReadOnly)

        self._audio_sink = QAudioSink(out_dev, fmt, self)
        self._audio_sink.stateChanged.connect(self._on_sink_state)
        self._is_previewing = True
        self._audio_sink.start(self._preview_buf)
        self._preview_timer.start()
        self.preview_changed.emit(True, 0.0)
        self.status_msg.emit("Đang nghe thử trên loa máy tính...")
        return True

    def stop_pc_preview(self) -> None:
        was_previewing = self._is_previewing
        self._preview_timer.stop()
        self._is_previewing = False

        if self._audio_sink is not None:
            try:
                self._audio_sink.stateChanged.disconnect(self._on_sink_state)
            except Exception:
                pass
            self._audio_sink.stop()
            self._audio_sink.deleteLater()
            self._audio_sink = None

        if self._preview_buf is not None:
            self._preview_buf.close()
            self._preview_buf.deleteLater()
            self._preview_buf = None

        self._preview_bytes = b""
        if was_previewing:
            self.preview_changed.emit(False, 0.0)

    def _on_sink_state(self, state: QAudio.State) -> None:
        if state in (QAudio.State.IdleState, QAudio.State.StoppedState) and self._is_previewing:
            self.stop_pc_preview()
            self.status_msg.emit("Đã phát thử xong trên máy tính.")

    def _on_preview_tick(self) -> None:
        if not self._is_previewing or self._preview_buf is None:
            return
        total = max(1, len(self._preview_bytes))
        pos = self._preview_buf.pos()
        self.preview_changed.emit(True, min(1.0, float(pos) / float(total)))
