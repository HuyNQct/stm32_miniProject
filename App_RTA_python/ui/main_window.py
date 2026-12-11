import sys
import numpy as np
import pyqtgraph as pg
from PyQt6.QtCore import Qt, QThread, QTimer, QVariantAnimation, QEasingCurve
from PyQt6.QtGui import QKeySequence, QShortcut, QGuiApplication
from PyQt6.QtWidgets import (
    QMainWindow, QVBoxLayout, QHBoxLayout,
    QLabel, QFrame
)

from config import LIGHT_QSS, PALETTE, FONT_MONO, RTA_FLAG_STREAM_EN, RTA_FLAG_PARITY_ERR
from serial_worker import SerialWorker
from ui.ambient_canvas import AmbientCanvasWidget
from ui.liquid_widgets import LiquidGlassButton
from ui.mac_glass import enable_macos_liquid_glass
from ui.spectrum_widget import SpectrumWidget
from ui.waveform_widget import WaveformWidget
from ui.sidebar_widget import SidebarWidget


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("STM32F103 Audio RTA — Bare-Metal Telemetry Analyzer")
        self.resize(1420, 860)
        self.setMinimumSize(1080, 680)
        self._want_mac_glass = (sys.platform == "darwin" and QGuiApplication.platformName() == "cocoa")
        self._mac_glass_applied = False
        if self._want_mac_glass:
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setStyleSheet(LIGHT_QSS)
        pg.setConfigOptions(antialias=False, useOpenGL=False)

        self.worker = SerialWorker()
        self.worker.status_msg.connect(self._on_status)
        self._is_sim = False
        self._last_state_key = ""
        self._last_good_frames = -1
        self._last_rms_norm = 0.0
        self._telemetry_div = 0
        self._sidebar_open = True
        self._sidebar_width = 364

        self._sidebar_anim = QVariantAnimation(self)
        self._sidebar_anim.setDuration(240)
        self._sidebar_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._sidebar_anim.valueChanged.connect(self._on_sidebar_anim_step)
        self._sidebar_anim.finished.connect(self._on_sidebar_anim_done)

        self._build_ui()
        self._connect_signals()

        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self._on_tick)
        self.timer.start(16)

    def _build_ui(self) -> None:
        self.ambient = AmbientCanvasWidget(self)
        self.setCentralWidget(self.ambient)

        root = QVBoxLayout(self.ambient)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        top = QFrame(objectName="TopBar")
        top.setFixedHeight(48)
        top_lay = QHBoxLayout(top)
        top_lay.setContentsMargins(14, 0, 12, 0)
        top_lay.setSpacing(10)

        lbl_mark = QLabel("◆")
        lbl_mark.setStyleSheet(f"color: {PALETTE['accent']}; font-size: 13px;")
        top_lay.addWidget(lbl_mark)

        top_lay.addWidget(QLabel("STM32F103 Audio RTA", objectName="BrandTitle"))

        self.lbl_state_pill = QLabel("STANDBY")
        self.lbl_state_pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top_lay.addWidget(self.lbl_state_pill)
        self._apply_state_pill("STANDBY", PALETTE["muted"], "rgba(218, 228, 238, 175)", "rgba(176, 194, 210, 165)")

        self.lbl_status = QLabel("Sẵn sàng kết nối UART hoặc chạy mô phỏng.", objectName="MutedText")
        top_lay.addWidget(self.lbl_status)
        top_lay.addStretch()

        self.chip_fs = QLabel("Fs  --- kHz", objectName="ReadoutChip")
        self.chip_ber = QLabel("BER  0.000%", objectName="ReadoutChip")
        self.chip_dma = QLabel("DMA Ovr  0", objectName="ReadoutChip")
        self.chip_fps = QLabel("Rate  0.0 FPS", objectName="ReadoutChip")
        for chip in (self.chip_fs, self.chip_ber, self.chip_dma, self.chip_fps):
            top_lay.addWidget(chip)

        self.btn_ambient = LiquidGlassButton("Môi trường: Bật", variant="compact")
        self.btn_ambient.set_active(True, animate=False)
        self.btn_ambient.clicked.connect(self._toggle_ambient)
        top_lay.addWidget(self.btn_ambient)

        self.btn_toggle_side = LiquidGlassButton("Ẩn bảng điều khiển", variant="compact")
        self.btn_toggle_side.clicked.connect(self._toggle_sidebar)
        top_lay.addWidget(self.btn_toggle_side)
        root.addWidget(top)

        shortcut_side = QShortcut(QKeySequence("Ctrl+B"), self)
        shortcut_side.activated.connect(self._toggle_sidebar)

        body = QHBoxLayout()
        body.setSpacing(12)

        left_col = QVBoxLayout()
        left_col.setSpacing(12)
        self.spectrum = SpectrumWidget()
        self.waveform = WaveformWidget()
        left_col.addWidget(self.spectrum, stretch=1)
        left_col.addWidget(self.waveform, stretch=0)
        body.addLayout(left_col, stretch=1)

        self.sidebar = SidebarWidget()
        self._sidebar_width = self.sidebar.width()
        body.addWidget(self.sidebar)
        root.addLayout(body, stretch=1)

    def _apply_state_pill(self, text: str, fg: str, bg: str, border: str) -> None:
        key = f"{text}:{fg}:{bg}"
        if key == self._last_state_key:
            return
        self._last_state_key = key
        self.lbl_state_pill.setText(text)
        self.lbl_state_pill.setStyleSheet(
            f"font-family: {FONT_MONO}; font-size: 11px; font-weight: 600; "
            f"color: {fg}; background-color: {bg}; border: 1px solid {border}; "
            f"border-radius: 7px; padding: 0px 9px; min-height: 24px; max-height: 24px;"
        )

    def _connect_signals(self) -> None:
        self.sidebar.connect_requested.connect(self._toggle_connect)
        self.sidebar.sim_requested.connect(self._toggle_sim)
        self.sidebar.cmd_requested.connect(self.worker.send_command)
        self.sidebar.reset_stats_req.connect(self.worker.reset_stats)
        self.sidebar.dsp_changed.connect(self._on_dsp_changed)

        self.sidebar.recorder.play_stm32_requested.connect(self.worker.play_audio_bytes)
        self.sidebar.recorder.stop_stm32_requested.connect(self.worker.stop_audio_playback)
        self.sidebar.recorder.stm32_rec_toggled.connect(self.worker.set_stm32_recording)
        self.sidebar.recorder.status_msg.connect(self._on_status)
        self.worker.playback_state_changed.connect(self.sidebar.set_i2s_playing)
        self.worker.playback_progress.connect(self.sidebar.recorder.set_stm32_progress)
        self.worker.finished.connect(self._on_worker_finished)

    def _on_dsp_changed(self, *args) -> None:
        self.spectrum.apply_dsp_settings(*args)
        self._last_good_frames = -1

    def _toggle_ambient(self) -> None:
        enabled = not self.ambient.is_ambient_enabled()
        self.ambient.set_ambient_enabled(enabled)
        self.btn_ambient.setText("Môi trường: Bật" if enabled else "Môi trường: Tắt")
        self.btn_ambient.set_active(enabled, animate=True)

    def _toggle_sidebar(self) -> None:
        self._sidebar_open = not self._sidebar_open
        self.btn_toggle_side.setText(
            "Ẩn bảng điều khiển" if self._sidebar_open else "Mở bảng điều khiển"
        )
        self._sidebar_anim.stop()
        if self._sidebar_open:
            cur_w = self.sidebar.width() if self.sidebar.isVisible() else 0
            self.sidebar.setFixedWidth(cur_w)
            self.sidebar.show()
            self._sidebar_anim.setStartValue(float(cur_w))
            self._sidebar_anim.setEndValue(float(self._sidebar_width))
        else:
            cur_w = self.sidebar.width() if self.sidebar.isVisible() else 0
            self._sidebar_anim.setStartValue(float(cur_w))
            self._sidebar_anim.setEndValue(0.0)
        self._sidebar_anim.start()

    def _on_sidebar_anim_step(self, value) -> None:
        w = max(0, int(round(float(value))))
        self.sidebar.setFixedWidth(w)

    def _on_sidebar_anim_done(self) -> None:
        if not self._sidebar_open:
            self.sidebar.hide()
        else:
            self.sidebar.setFixedWidth(self._sidebar_width)
        self.ambient.invalidate_mask()

    def _flush_stm32_rec_chunks(self) -> None:
        chunks = self.worker.drain_stm32_recording()
        if not chunks:
            return
        rec_engine = self.sidebar.recorder.engine
        cur_fs = chunks[0][1]
        group = [chunks[0][0]]
        for arr, fs_c in chunks[1:]:
            if fs_c == cur_fs:
                group.append(arr)
            else:
                merged = group[0] if len(group) == 1 else np.concatenate(group)
                rec_engine.feed_stm32_audio(merged, cur_fs)
                cur_fs = fs_c
                group = [arr]
        merged = group[0] if len(group) == 1 else np.concatenate(group)
        rec_engine.feed_stm32_audio(merged, cur_fs)

    def _toggle_connect(self, data_port: str) -> None:
        if self.worker.isRunning():
            if self.sidebar.recorder.engine.is_stm32_recording():
                self._flush_stm32_rec_chunks()
                self.sidebar.recorder.engine.stop_recording()
            self.worker.stop()
            self.sidebar.set_connection_state(False, False)
        else:
            if not data_port:
                self._on_status("Chưa chọn cổng USART1 (921600 8-E-1).")
                return
            self._is_sim = False
            self._last_good_frames = -1
            self._last_rms_norm = 0.0
            self.worker.configure(data_port, sim_mode=False)
            self.worker.start(QThread.Priority.HighestPriority)
            self.sidebar.set_connection_state(True, False)

    def _toggle_sim(self) -> None:
        if self.worker.isRunning():
            if self.sidebar.recorder.engine.is_stm32_recording():
                self._flush_stm32_rec_chunks()
                self.sidebar.recorder.engine.stop_recording()
            self.worker.stop()
            self.sidebar.set_connection_state(False, False)
        else:
            self._is_sim = True
            self._last_good_frames = -1
            self._last_rms_norm = 0.0
            self.worker.configure("", sim_mode=True)
            self.worker.start(QThread.Priority.HighPriority)
            self.sidebar.set_connection_state(True, True)

    def _on_worker_finished(self) -> None:
        self._is_sim = False
        self.sidebar.set_connection_state(False, False)

    def _on_status(self, msg: str) -> None:
        self.lbl_status.setText(msg)

    def _on_tick(self) -> None:
        snap = self.worker.get_snapshot(self._last_good_frames)

        running = self.worker.isRunning()
        stream_active = False
        if not running:
            self._apply_state_pill(
                "STANDBY", PALETTE["muted"],
                "rgba(218, 228, 238, 175)", "rgba(176, 194, 210, 165)"
            )
        elif snap.tx_playing:
            self._apply_state_pill(
                "I2S TX PLAY", PALETTE["accent"],
                "rgba(14, 110, 125, 34)", "rgba(14, 110, 125, 110)"
            )
        else:
            stream_on = bool(snap.status_flags & RTA_FLAG_STREAM_EN)
            parity_inj = bool(snap.status_flags & RTA_FLAG_PARITY_ERR)
            if parity_inj:
                self._apply_state_pill(
                    "PARITY FAULT", PALETTE["err"],
                    "rgba(240, 223, 223, 210)", "rgba(214, 176, 176, 195)"
                )
            elif not stream_on:
                self._apply_state_pill(
                    "PAUSED", PALETTE["warn"],
                    "rgba(241, 230, 210, 210)", "rgba(216, 188, 142, 195)"
                )
            elif self._is_sim:
                self._apply_state_pill(
                    "SIMULATION", PALETTE["accent"],
                    "rgba(14, 110, 125, 34)", "rgba(14, 110, 125, 110)"
                )
                stream_active = True
            else:
                self._apply_state_pill(
                    "LIVE 8E1", PALETTE["ok"],
                    "rgba(220, 236, 226, 210)", "rgba(165, 204, 180, 195)"
                )
                stream_active = True

        self._telemetry_div = (self._telemetry_div + 1) % 6
        if self._telemetry_div == 0:
            err_rate = self.sidebar.update_telemetry(snap)
            self.chip_fs.setText(f"Fs  {snap.fs_hz // 1000} kHz" if running else "Fs  --- kHz")
            self.chip_ber.setText(f"BER  {err_rate:.3f}%")
            self.chip_dma.setText(f"DMA Ovr  {snap.dma_overrun}")
            self.chip_fps.setText(f"Rate  {snap.fps:4.1f} FPS")

        if self.sidebar.recorder.engine.is_stm32_recording():
            if not running:
                self._flush_stm32_rec_chunks()
                self.sidebar.recorder.engine.stop_recording()
            else:
                self._flush_stm32_rec_chunks()

        if snap.win_samples is not None and snap.env_peak is not None and snap.env_rms is not None:
            self._last_rms_norm = float(snap.env_rms[-1]) if len(snap.env_rms) > 0 else 0.0
            self._last_good_frames = snap.good_frames
            self.spectrum.update_spectrum(snap.win_samples, snap.fs_hz, snap.good_frames)
            self.waveform.update_waveform(snap.env_peak, snap.env_rms, snap.latest_rms_dbfs, snap.dc_bias_raw)
        elif stream_active:
            self.spectrum.step_animation()

        rms_norm = self._last_rms_norm if stream_active else 0.0
        bass_e, mid_e, high_e = self.spectrum.band_energy
        self.ambient.update_environment(rms_norm, bass_e, mid_e, high_e, active=stream_active)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if self._want_mac_glass and not self._mac_glass_applied:
            self._mac_glass_applied = True
            if enable_macos_liquid_glass(self, corner_radius=0.0):
                self.ambient.set_glass_mode(True)

    def closeEvent(self, event) -> None:
        self.sidebar.recorder.engine.stop_recording()
        self.sidebar.recorder.engine.stop_pc_preview()
        self.worker.stop()
        super().closeEvent(event)