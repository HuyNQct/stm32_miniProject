import numpy as np
from PyQt6.QtCore import Qt, QRectF, pyqtSignal
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QPainterPath
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QComboBox, QSlider, QFrame, QFileDialog
)

from audio_recorder import AudioRecorderEngine
from config import PALETTE, FONT_MONO, I2S_SAMPLE_RATE
from ui.liquid_widgets import LiquidGlassButton


def _make_hairline() -> QFrame:
    line = QFrame(objectName="Hairline")
    line.setFrameShape(QFrame.Shape.HLine)
    return line


class ClipWaveformWidget(QWidget):
    """Widget vẽ nhanh bao sóng bản thu âm, mức VU trực tiếp và con trỏ phát I2S/PC."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(76)
        self._peak = np.zeros(0, dtype=np.float32)
        self._rms = np.zeros(0, dtype=np.float32)
        self._vu_rms = 0.0
        self._vu_peak = 0.0
        self._is_recording = False
        self._progress = 0.0
        self._is_playing = False

    def set_waveform(self, peak: np.ndarray, rms: np.ndarray) -> None:
        self._peak = peak
        self._rms = rms
        self.update()

    def set_vu(self, rms: float, peak: float, recording: bool) -> None:
        self._vu_rms = rms
        self._vu_peak = peak
        self._is_recording = recording
        self.update()

    def set_playback(self, playing: bool, progress: float) -> None:
        self._is_playing = playing
        self._progress = max(0.0, min(1.0, progress))
        self.update()

    def paintEvent(self, event) -> None:
        del event
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        rect = QRectF(0.5, 0.5, self.width() - 1.0, self.height() - 1.0)
        bg_path = QPainterPath()
        bg_path.addRoundedRect(rect, 7.0, 7.0)
        p.fillPath(bg_path, QBrush(QColor(PALETTE["well"])))
        p.setPen(QPen(QColor(PALETTE["hairline"]), 1.0))
        p.drawPath(bg_path)

        inner_l = 8.0
        inner_r = self.width() - 8.0
        inner_w = max(10.0, inner_r - inner_l)
        vu_space = 8.0 if self._is_recording else 0.0
        wave_top = 6.0
        wave_bot = self.height() - 6.0 - vu_space
        mid_y = (wave_top + wave_bot) * 0.5
        half_h = max(4.0, (wave_bot - wave_top) * 0.48)

        # Đường trung tâm 0 dB
        p.setPen(QPen(QColor(PALETTE["hairline"]), 1.0))
        p.drawLine(int(inner_l), int(mid_y), int(inner_r), int(mid_y))

        n = len(self._peak)
        if n > 0:
            step = inner_w / float(n)
            bar_w = max(1.3, step * 0.68)
            played_x = inner_l + self._progress * inner_w if self._is_playing else -1.0

            if self._is_playing and played_x > inner_l:
                p.fillRect(
                    QRectF(inner_l, wave_top, played_x - inner_l, wave_bot - wave_top),
                    QBrush(QColor(10, 122, 143, 18)),
                )

            pk_brush = QBrush(QColor(56, 189, 248, 105))
            rms_brush = QBrush(QColor(10, 122, 143, 220))
            rec_pk_brush = QBrush(QColor(239, 68, 68, 85))
            rec_rms_brush = QBrush(QColor(220, 38, 38, 200))

            use_pk = rec_pk_brush if self._is_recording else pk_brush
            use_rms = rec_rms_brush if self._is_recording else rms_brush

            for i in range(n):
                cx = inner_l + (i + 0.5) * step
                x0 = cx - bar_w * 0.5
                ph = max(1.5, float(self._peak[i]) * half_h)
                rh = max(1.0, float(self._rms[i]) * half_h)
                p.fillRect(QRectF(x0, mid_y - ph, bar_w, 2.0 * ph), use_pk)
                p.fillRect(QRectF(x0, mid_y - rh, bar_w, 2.0 * rh), use_rms)

            if self._is_playing:
                p.setPen(QPen(QColor(PALETTE["accent"]), 1.8))
                p.drawLine(int(played_x), int(wave_top), int(played_x), int(wave_bot))
        else:
            p.setPen(QPen(QColor(PALETTE["dim"])))
            font = p.font()
            font.setPointSize(11)
            p.setFont(font)
            p.drawText(
                QRectF(inner_l, wave_top, inner_w, wave_bot - wave_top),
                Qt.AlignmentFlag.AlignCenter,
                "Chưa có bản thu · Bấm Thu âm hoặc Mở WAV",
            )

        if self._is_recording:
            vu_y = self.height() - 8.0
            p.fillRect(QRectF(inner_l, vu_y, inner_w, 4.0), QBrush(QColor("#DCE6EE")))
            vu_w = inner_w * max(0.0, min(1.0, self._vu_rms))
            vu_color = QColor(PALETTE["err"] if self._vu_peak > 0.92 else PALETTE["accent"])
            if vu_w > 0.5:
                p.fillRect(QRectF(inner_l, vu_y, vu_w, 4.0), QBrush(vu_color))
            pk_x = inner_l + inner_w * max(0.0, min(1.0, self._vu_peak))
            p.fillRect(QRectF(max(inner_l, pk_x - 1.0), vu_y - 0.5, 2.0, 5.0), QBrush(QColor(PALETTE["peak"])))

        p.end()


class RecorderTabWidget(QWidget):
    """Tab Thu âm (Module Micro STM32 / Micro PC) & Phát lại qua STM32 (TIM1 + SPI1 I2S -> MAX98357)."""

    STM32_MIC_LABEL = "Module Micro STM32 (ADC PA0)"

    play_stm32_requested = pyqtSignal(bytes)
    stop_stm32_requested = pyqtSignal()
    stm32_rec_toggled = pyqtSignal(bool)
    status_msg = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.engine = AudioRecorderEngine(self)
        self._conn_running = False
        self._stm32_playing = False
        self._last_badge_key = ""

        self._build_ui()
        self._connect_signals()
        self.refresh_microphones()
        self._sync_ui_states()

    def _build_ui(self) -> None:
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(10)

        # Tiêu đề + huy hiệu trạng thái
        hdr = QHBoxLayout()
        hdr.addWidget(QLabel("Thu âm & Phát I2S", objectName="PanelTitle"))
        hdr.addStretch()
        self.lbl_badge = QLabel("SẴN SÀNG")
        hdr.addWidget(self.lbl_badge)
        lay.addLayout(hdr)

        # Chọn nguồn micro (Module STM32 ADC PA0 hoặc Micro PC)
        mic_col = QVBoxLayout()
        mic_col.setSpacing(6)
        mic_col.addWidget(QLabel("Nguồn thu âm (Micro)", objectName="SectionTitle"))

        src_row = QHBoxLayout()
        src_row.setSpacing(6)
        self.btn_src_stm32 = LiquidGlassButton("Micro STM32 (PA0)", variant="compact")
        self.btn_src_pc = LiquidGlassButton("Micro PC", variant="compact")
        self.btn_src_stm32.clicked.connect(lambda: self._select_mic_source("stm32"))
        self.btn_src_pc.clicked.connect(lambda: self._select_mic_source("pc"))
        src_row.addWidget(self.btn_src_stm32, stretch=1)
        src_row.addWidget(self.btn_src_pc, stretch=1)
        mic_col.addLayout(src_row)

        mic_row = QHBoxLayout()
        mic_row.setSpacing(6)
        self.cb_mic = QComboBox()
        self.cb_mic.currentIndexChanged.connect(lambda _: self._sync_ui_states())
        mic_row.addWidget(self.cb_mic, stretch=1)
        self.btn_scan_mic = LiquidGlassButton("Quét", variant="compact")
        self.btn_scan_mic.clicked.connect(self.refresh_microphones)
        mic_row.addWidget(self.btn_scan_mic)
        mic_col.addLayout(mic_row)

        in_gain_top = QHBoxLayout()
        in_gain_top.addWidget(QLabel("Khuếch đại Micro (Input Gain)", objectName="SectionTitle"))
        in_gain_top.addStretch()
        self.lbl_in_gain = QLabel("100%")
        self.lbl_in_gain.setStyleSheet(
            f"font-family: {FONT_MONO}; font-size: 12px; font-weight: 600; color: {PALETTE['ink']};"
        )
        in_gain_top.addWidget(self.lbl_in_gain)
        mic_col.addLayout(in_gain_top)

        self.sld_in_gain = QSlider(Qt.Orientation.Horizontal)
        self.sld_in_gain.setRange(50, 1200)
        self.sld_in_gain.setSingleStep(25)
        self.sld_in_gain.setValue(100)
        self.sld_in_gain.valueChanged.connect(self._on_in_gain_changed)
        mic_col.addWidget(self.sld_in_gain)

        lay.addLayout(mic_col)

        # Khung sóng âm bản thu + thanh VU trực tiếp
        self.clip_wave = ClipWaveformWidget()
        lay.addWidget(self.clip_wave)

        # Hàng thông số thời lượng & dung lượng PCM
        info_row = QHBoxLayout()
        info_row.setSpacing(6)
        self.chip_dur = QLabel("00:00.0", objectName="ReadoutChip")
        self.chip_fmt = QLabel(f"{I2S_SAMPLE_RATE / 1000.0:.2f} kHz · 16b", objectName="ReadoutChip")
        self.chip_size = QLabel("0.0 KB", objectName="ReadoutChip")
        info_row.addWidget(self.chip_dur)
        info_row.addWidget(self.chip_fmt, stretch=1)
        info_row.addWidget(self.chip_size)
        lay.addLayout(info_row)

        # Nút thu âm chính
        self.btn_record = LiquidGlassButton("Bắt đầu thu âm", variant="danger")
        self.btn_record.clicked.connect(self._on_record_click)
        lay.addWidget(self.btn_record)

        # Hàng thao tác tệp & âm thử
        util_row = QHBoxLayout()
        util_row.setSpacing(6)
        self.btn_load_wav = LiquidGlassButton("Mở WAV", variant="compact")
        self.btn_save_wav = LiquidGlassButton("Lưu WAV", variant="compact")
        self.btn_tone = LiquidGlassButton("Tone 440", variant="compact")
        self.btn_clear = LiquidGlassButton("Xóa", variant="compact")
        self.btn_load_wav.clicked.connect(self._on_load_wav)
        self.btn_save_wav.clicked.connect(self._on_save_wav)
        self.btn_tone.clicked.connect(self._on_tone_click)
        self.btn_clear.clicked.connect(self._on_clear_click)
        for b in (self.btn_load_wav, self.btn_save_wav, self.btn_tone, self.btn_clear):
            util_row.addWidget(b, stretch=1)
        lay.addLayout(util_row)

        lay.addSpacing(2)
        lay.addWidget(_make_hairline())
        lay.addSpacing(2)

        # Khối phát lại qua MAX98375
        lay.addWidget(QLabel("Phát loa MAX98375 (TIM1 + SPI1)", objectName="PanelTitle"))

        vol_blk = QVBoxLayout()
        vol_blk.setSpacing(4)
        vol_top = QHBoxLayout()
        vol_top.addWidget(QLabel("Âm lượng đầu ra (Gain)", objectName="SectionTitle"))
        vol_top.addStretch()
        self.lbl_gain = QLabel("100%")
        self.lbl_gain.setStyleSheet(
            f"font-family: {FONT_MONO}; font-size: 12px; font-weight: 600; color: {PALETTE['ink']};"
        )
        vol_top.addWidget(self.lbl_gain)
        vol_blk.addLayout(vol_top)

        self.sld_gain = QSlider(Qt.Orientation.Horizontal)
        self.sld_gain.setRange(10, 400)
        self.sld_gain.setValue(100)
        self.sld_gain.valueChanged.connect(lambda v: self.lbl_gain.setText(f"{v}%"))
        vol_blk.addWidget(self.sld_gain)
        lay.addLayout(vol_blk)

        self.btn_preview = LiquidGlassButton("Nghe thử trên PC")
        self.btn_preview.clicked.connect(self._on_preview_click)
        lay.addWidget(self.btn_preview)

        self.btn_play_stm32 = LiquidGlassButton("Phát qua STM32 (I2S)", variant="primary")
        self.btn_play_stm32.clicked.connect(self._on_play_stm32_click)
        lay.addWidget(self.btn_play_stm32)

        hint = QLabel("USART1 921600 8E1 · Header PLAY + PCM Mono 16-bit")
        hint.setObjectName("MutedText")
        hint.setStyleSheet(f"color: {PALETTE['dim']}; font-size: 11px;")
        lay.addWidget(hint)

        lay.addStretch()

    def _connect_signals(self) -> None:
        self.engine.level_changed.connect(self._on_level_changed)
        self.engine.clip_changed.connect(self._on_clip_changed)
        self.engine.recording_changed.connect(self._on_recording_changed)
        self.engine.preview_changed.connect(self._on_preview_changed)
        self.engine.status_msg.connect(self.status_msg.emit)

    def _apply_badge(self, text: str, fg: str, bg: str, bd: str) -> None:
        key = f"{text}:{fg}:{bg}"
        if key == self._last_badge_key:
            return
        self._last_badge_key = key
        self.lbl_badge.setText(text)
        self.lbl_badge.setStyleSheet(
            f"font-family: {FONT_MONO}; font-size: 11px; font-weight: 600; "
            f"color: {fg}; background-color: {bg}; border: 1px solid {bd}; "
            f"border-radius: 4px; padding: 2px 6px;"
        )

    def _on_in_gain_changed(self, value: int) -> None:
        self.lbl_in_gain.setText(f"{value}%")
        self.engine.set_input_gain(value / 100.0)

    def _select_mic_source(self, kind: str) -> None:
        if self.engine.is_recording() or self._stm32_playing:
            return
        for idx in range(self.cb_mic.count()):
            data = self.cb_mic.itemData(idx)
            if isinstance(data, tuple) and data[0] == kind:
                self.cb_mic.setCurrentIndex(idx)
                if kind == "pc" and self.sld_in_gain.value() < 300:
                    self.sld_in_gain.setValue(400)
                elif kind == "stm32" and self.sld_in_gain.value() > 150:
                    self.sld_in_gain.setValue(100)
                return
        if kind == "pc":
            self.status_msg.emit("Không tìm thấy Micro PC — hãy bấm Quét hoặc kiểm tra quyền Micro.")

    def refresh_microphones(self) -> None:
        prev = self.cb_mic.currentText()
        self.cb_mic.blockSignals(True)
        self.cb_mic.clear()
        self.cb_mic.addItem(self.STM32_MIC_LABEL, ("stm32", -1))
        for i, d in enumerate(self.engine.list_input_devices()):
            self.cb_mic.addItem(f"PC: {d}", ("pc", i))
        idx = self.cb_mic.findText(prev)
        if idx >= 0:
            self.cb_mic.setCurrentIndex(idx)
        else:
            self.cb_mic.setCurrentIndex(0)
        self.cb_mic.blockSignals(False)
        self._sync_ui_states()

    def set_connection_state(self, running: bool) -> None:
        self._conn_running = running
        if not running:
            if self.engine.is_stm32_recording():
                self.engine.stop_recording()
            if self._stm32_playing:
                self._stm32_playing = False
                self.clip_wave.set_playback(False, 0.0)
        self._sync_ui_states()

    def set_stm32_playing(self, playing: bool) -> None:
        self._stm32_playing = playing
        if not playing:
            self.clip_wave.set_playback(False, 0.0)
        self._sync_ui_states()

    def set_stm32_progress(self, progress: float) -> None:
        if self._stm32_playing:
            self.clip_wave.set_playback(True, progress)
            pct = int(round(progress * 100.0))
            self.btn_play_stm32.setText(f"Dừng phát I2S ({pct}%)")

    def _sync_ui_states(self) -> None:
        rec = self.engine.is_recording()
        prev = self.engine.is_previewing()
        has_clip = self.engine.has_audio()
        stm_play = self._stm32_playing

        if rec:
            self._apply_badge("ĐANG THU", PALETTE["err"], PALETTE["err_bg"], PALETTE["err_bd"])
            self.btn_record.setText("Dừng thu âm")
            self.btn_record.set_variant("danger")
            self.btn_record.set_active(True)
        else:
            if stm_play:
                self._apply_badge("PHÁT I2S", PALETTE["accent"], PALETTE["accent_soft"], "#9CD4E0")
            elif prev:
                self._apply_badge("NGHE PC", PALETTE["ok"], PALETTE["ok_bg"], PALETTE["ok_bd"])
            else:
                self._apply_badge("SẴN SÀNG", PALETTE["ok"], PALETTE["ok_bg"], PALETTE["ok_bd"])
            self.btn_record.setText("Bắt đầu thu âm")
            self.btn_record.set_variant("danger")
            self.btn_record.set_active(False)

        can_record = (not stm_play) and (self.cb_mic.count() > 0)
        self.btn_record.setEnabled(can_record)
        src_enabled = not rec and not stm_play
        self.cb_mic.setEnabled(src_enabled)
        self.btn_scan_mic.setEnabled(src_enabled)
        self.btn_src_stm32.setEnabled(src_enabled)
        self.btn_src_pc.setEnabled(src_enabled)

        cur_data = self.cb_mic.currentData()
        is_stm32_src = isinstance(cur_data, tuple) and cur_data[0] == "stm32"
        self.btn_src_stm32.set_active(is_stm32_src, animate=True)
        self.btn_src_pc.set_active(not is_stm32_src, animate=True)

        self.btn_load_wav.setEnabled(not rec and not stm_play and not prev)
        self.btn_save_wav.setEnabled(has_clip and not rec and not stm_play)
        self.btn_tone.setEnabled(not rec and not stm_play and not prev)
        self.btn_clear.setEnabled(has_clip and not rec and not stm_play)

        self.btn_preview.setText("Dừng nghe thử" if prev else "Nghe thử trên PC")
        self.btn_preview.setEnabled(has_clip and not rec and not stm_play)

        if stm_play:
            self.btn_play_stm32.setText("Dừng phát I2S")
            self.btn_play_stm32.setEnabled(True)
        else:
            self.btn_play_stm32.setText("Phát qua STM32 (I2S)")
            self.btn_play_stm32.setEnabled(has_clip and not rec and self._conn_running)

    def _on_level_changed(self, rms: float, peak: float) -> None:
        self.clip_wave.set_vu(rms, peak, self.engine.is_recording())

    def _on_clip_changed(self, dur_s: float, n_samples: int) -> None:
        m, s = divmod(dur_s, 60.0)
        self.chip_dur.setText(f"{int(m):02d}:{s:04.1f}")
        kb = (n_samples * 2) / 1024.0
        self.chip_size.setText(f"{kb:.1f} KB")
        pk, rms = self.engine.get_envelope(n_bars=110)
        self.clip_wave.set_waveform(pk, rms)
        self._sync_ui_states()

    def _on_recording_changed(self, recording: bool) -> None:
        if not recording:
            self.stm32_rec_toggled.emit(False)
            self.clip_wave.set_vu(0.0, 0.0, False)
        self._sync_ui_states()

    def _on_preview_changed(self, playing: bool, progress: float) -> None:
        self.clip_wave.set_playback(playing, progress)
        self._sync_ui_states()

    def _on_record_click(self) -> None:
        if self.engine.is_recording():
            self.engine.stop_recording()
            return

        src = self.cb_mic.currentData()
        if isinstance(src, tuple) and src[0] == "stm32":
            if not self._conn_running:
                self.status_msg.emit(
                    "Hãy kết nối STM32 (tab Kết nối) trước khi thu từ Module Micro STM32."
                )
                return
            self.stm32_rec_toggled.emit(True)
            self.engine.start_stm32_recording()
        elif isinstance(src, tuple) and src[0] == "pc":
            self.engine.start_recording(int(src[1]))
        else:
            self.engine.start_recording(0)

    def _on_preview_click(self) -> None:
        if self.engine.is_previewing():
            self.engine.stop_pc_preview()
        else:
            gain = self.sld_gain.value() / 100.0
            self.engine.start_pc_preview(gain=gain)

    def _on_play_stm32_click(self) -> None:
        if self._stm32_playing:
            self.stop_stm32_requested.emit()
            return
        self.engine.stop_pc_preview()
        gain = self.sld_gain.value() / 100.0
        pcm_bytes = self.engine.get_playback_bytes(gain=gain)
        if pcm_bytes:
            self.play_stm32_requested.emit(pcm_bytes)

    def _on_load_wav(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Chọn tệp âm thanh WAV", "", "Audio WAV (*.wav);;Tất cả (*)"
        )
        if path:
            self.engine.load_wav(path)

    def _on_save_wav(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Lưu bản thu WAV (35.16 kHz Mono)", "recording_i2s.wav", "Audio WAV (*.wav)"
        )
        if path:
            gain = self.sld_gain.value() / 100.0
            self.engine.save_wav(path, gain=gain)

    def _on_tone_click(self) -> None:
        self.engine.generate_test_tone(freq_hz=440.0, duration_s=1.5)

    def _on_clear_click(self) -> None:
        self.engine.clear()
        self.status_msg.emit("Đã xóa bản thu âm.")
