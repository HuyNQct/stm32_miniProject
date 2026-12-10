import pyqtgraph as pg
from PyQt6.QtCore import Qt, QThread, QTimer
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame
)

from config import LIGHT_QSS, PALETTE, FONT_MONO, RTA_FLAG_STREAM_EN, RTA_FLAG_PARITY_ERR
from serial_worker import SerialWorker
from ui.ambient_canvas import AmbientCanvasWidget
from ui.spectrum_widget import SpectrumWidget
from ui.waveform_widget import WaveformWidget
from ui.sidebar_widget import SidebarWidget


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("STM32F103 Audio RTA — Bare-Metal Telemetry Analyzer")
        self.resize(1400, 860)
        self.setMinimumSize(1060, 680)
        self.setStyleSheet(LIGHT_QSS)
        pg.setConfigOptions(antialias=False, useOpenGL=False)

        self.worker = SerialWorker()
        self.worker.status_msg.connect(self._on_status)
        self._is_sim = False
        self._last_state_key = ""
        self._last_good_frames = -1
        self._telemetry_div = 0

        self._build_ui()
        self._connect_signals()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._on_tick)
        self.timer.start(33)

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
        self._apply_state_pill("STANDBY", PALETTE["muted"], PALETTE["well"], PALETTE["hairline"])

        self.lbl_status = QLabel("Sẵn sàng kết nối UART hoặc chạy mô phỏng.", objectName="MutedText")
        top_lay.addWidget(self.lbl_status)
        top_lay.addStretch()

        self.chip_fs = QLabel("Fs  --- kHz", objectName="ReadoutChip")
        self.chip_ber = QLabel("BER  0.000%", objectName="ReadoutChip")
        self.chip_dma = QLabel("DMA Ovr  0", objectName="ReadoutChip")
        self.chip_fps = QLabel("Rate  0.0 FPS", objectName="ReadoutChip")
        for chip in (self.chip_fs, self.chip_ber, self.chip_dma, self.chip_fps):
            top_lay.addWidget(chip)

        self.btn_ambient = QPushButton("Môi trường: Bật", objectName="CompactBtn")
        self.btn_ambient.setProperty("active", True)
        self.btn_ambient.clicked.connect(self._toggle_ambient)
        top_lay.addWidget(self.btn_ambient)

        self.btn_toggle_side = QPushButton("Ẩn bảng điều khiển", objectName="CompactBtn")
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
            f"border-radius: 5px; padding: 0px 8px; min-height: 24px; max-height: 24px;"
        )

    def _connect_signals(self) -> None:
        self.sidebar.connect_requested.connect(self._toggle_connect)
        self.sidebar.sim_requested.connect(self._toggle_sim)
        self.sidebar.cmd_requested.connect(self.worker.send_command)
        self.sidebar.reset_stats_req.connect(self.worker.reset_stats)
        self.sidebar.dsp_changed.connect(self._on_dsp_changed)

        self.sidebar.recorder.play_stm32_requested.connect(self.worker.play_audio_bytes)
        self.sidebar.recorder.stop_stm32_requested.connect(self.worker.stop_audio_playback)
        self.sidebar.recorder.status_msg.connect(self._on_status)
        self.worker.playback_state_changed.connect(self.sidebar.set_i2s_playing)
        self.worker.playback_progress.connect(self.sidebar.recorder.set_stm32_progress)

    def _on_dsp_changed(self, *args) -> None:
        self.spectrum.apply_dsp_settings(*args)
        self._last_good_frames = -1

    def _toggle_ambient(self) -> None:
        enabled = not self.ambient.is_ambient_enabled()
        self.ambient.set_ambient_enabled(enabled)
        self.btn_ambient.setText("Môi trường: Bật" if enabled else "Môi trường: Tắt")
        self.btn_ambient.setProperty("active", enabled)
        self.btn_ambient.style().unpolish(self.btn_ambient)
        self.btn_ambient.style().polish(self.btn_ambient)

    def _toggle_sidebar(self) -> None:
        visible = not self.sidebar.isVisible()
        self.sidebar.setVisible(visible)
        self.btn_toggle_side.setText("Ẩn bảng điều khiển" if visible else "Mở bảng điều khiển")
        QTimer.singleShot(0, self.ambient.invalidate_mask)

    def _toggle_connect(self, data_port: str) -> None:
        if self.worker.isRunning():
            self.worker.stop()
            self.sidebar.set_connection_state(False, False)
        else:
            if not data_port:
                self._on_status("Chưa chọn cổng USART1 (921600 8-E-1).")
                return
            self._is_sim = False
            self._last_good_frames = -1
            self.worker.configure(data_port, sim_mode=False)
            self.worker.start(QThread.Priority.HighestPriority)
            self.sidebar.set_connection_state(True, False)

    def _toggle_sim(self) -> None:
        if self.worker.isRunning():
            self.worker.stop()
            self.sidebar.set_connection_state(False, False)
        else:
            self._is_sim = True
            self._last_good_frames = -1
            self.worker.configure("", sim_mode=True)
            self.worker.start(QThread.Priority.HighPriority)
            self.sidebar.set_connection_state(True, True)

    def _on_status(self, msg: str) -> None:
        self.lbl_status.setText(msg)

    def _on_tick(self) -> None:
        snap = self.worker.get_snapshot()

        running = self.worker.isRunning()
        stream_active = False
        if not running:
            self._apply_state_pill("STANDBY", PALETTE["muted"], PALETTE["well"], PALETTE["hairline"])
        elif snap.tx_playing:
            self._apply_state_pill("I2S TX PLAY", PALETTE["accent"], PALETTE["accent_soft"], "#9CD4E0")
        else:
            stream_on = bool(snap.status_flags & RTA_FLAG_STREAM_EN)
            parity_inj = bool(snap.status_flags & RTA_FLAG_PARITY_ERR)
            if parity_inj:
                self._apply_state_pill("PARITY FAULT", PALETTE["err"], PALETTE["err_bg"], PALETTE["err_bd"])
            elif not stream_on:
                self._apply_state_pill("PAUSED", PALETTE["warn"], PALETTE["warn_bg"], PALETTE["warn_bd"])
            elif self._is_sim:
                self._apply_state_pill("SIMULATION", PALETTE["accent"], PALETTE["accent_soft"], "#9CD4E0")
                stream_active = True
            else:
                self._apply_state_pill("LIVE 8E1", PALETTE["ok"], PALETTE["ok_bg"], PALETTE["ok_bd"])
                stream_active = True

        self._telemetry_div = (self._telemetry_div + 1) % 3
        if self._telemetry_div == 0:
            err_rate = self.sidebar.update_telemetry(snap)
            self.chip_fs.setText(f"Fs  {snap.fs_hz // 1000} kHz" if running else "Fs  --- kHz")
            self.chip_ber.setText(f"BER  {err_rate:.3f}%")
            self.chip_dma.setText(f"DMA Ovr  {snap.dma_overrun}")
            self.chip_fps.setText(f"Rate  {snap.fps:4.1f} FPS")

        rms_norm = 0.0
        if snap.win_samples is not None:
            rms_norm = float(snap.env_rms[-1]) if len(snap.env_rms) > 0 else 0.0
            if snap.good_frames != self._last_good_frames:
                self._last_good_frames = snap.good_frames
                self.spectrum.update_spectrum(snap.win_samples, snap.fs_hz, snap.good_frames)
                self.waveform.update_waveform(snap.env_peak, snap.env_rms, snap.latest_rms_dbfs, snap.dc_bias_raw)

        bass_e, mid_e, high_e = self.spectrum.band_energy
        self.ambient.update_environment(rms_norm, bass_e, mid_e, high_e, active=stream_active)

    def closeEvent(self, event) -> None:
        self.sidebar.recorder.engine.stop_recording()
        self.sidebar.recorder.engine.stop_pc_preview()
        self.worker.stop()
        super().closeEvent(event)