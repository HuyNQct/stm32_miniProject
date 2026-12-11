import serial.tools.list_ports
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QComboBox, QSlider, QCheckBox, QFrame
)

from config import RTA_FLAG_STREAM_EN, RTA_FLAG_PARITY_ERR, PALETTE, FONT_MONO
from protocol import TelemetrySnapshot
from ui.liquid_widgets import LiquidGlassButton, LiquidSegmentedControl, SmoothStackedWidget
from ui.recorder_widget import RecorderTabWidget


def _make_hairline() -> QFrame:
    line = QFrame(objectName="Hairline")
    line.setFrameShape(QFrame.Shape.HLine)
    return line


def _set_btn_active(btn: LiquidGlassButton, active: bool) -> None:
    btn.set_active(active, animate=True)


class SidebarWidget(QWidget):
    connect_requested = pyqtSignal(str)
    sim_requested     = pyqtSignal()
    cmd_requested     = pyqtSignal(str)
    reset_stats_req   = pyqtSignal()
    dsp_changed = pyqtSignal(float, float, float, float, float, bool, bool, bool, bool)

    def __init__(self):
        super().__init__()
        self.setFixedWidth(364)
        self._is_running = False
        self._is_i2s_playing = False
        self._fs_buttons: dict[int, LiquidGlassButton] = {}
        self._last_err_tier: int = -1
        self._last_ovr_zero: bool | None = None
        self._last_stream_on: bool | None = None
        self._last_parity_inj: bool | None = None
        self._last_active_fs: int = -1
        self._build_ui()
        self.refresh_ports()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)

        self.recorder = RecorderTabWidget()
        self.tabs = SmoothStackedWidget()

        pages = [
            ("Kết nối", self._build_control_tab(), 15),
            ("Xử lý phổ", self._build_dsp_tab(), 18),
            ("Thu âm", self.recorder, 14),
            ("Chẩn đoán", self._build_telemetry_tab(), 18),
        ]
        self.segmented = LiquidSegmentedControl([(label, w) for label, _, w in pages])
        self.segmented.currentChanged.connect(self.tabs.setCurrentIndex)
        for _, widget, _ in pages:
            self.tabs.addWidget(widget)

        root.addWidget(self.segmented)

        pane_card = QFrame(objectName="GlassPane")
        pane_lay = QVBoxLayout(pane_card)
        pane_lay.setContentsMargins(0, 0, 0, 0)
        pane_lay.setSpacing(0)
        pane_lay.addWidget(self.tabs)
        root.addWidget(pane_card, stretch=1)

        self.segmented.setCurrentIndex(0, animate=False)

    def _select_tab(self, index: int) -> None:
        self.segmented.setCurrentIndex(index, animate=True)

    def _build_control_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(12)

        lay.addWidget(QLabel("Giao tiếp Song công (USART1)", objectName="PanelTitle"))

        col_data = QVBoxLayout()
        col_data.setSpacing(4)
        col_data.addWidget(QLabel("Cổng nối tiếp · USART1 (921600 8E1)", objectName="SectionTitle"))
        self.cb_data = QComboBox()
        col_data.addWidget(self.cb_data)
        lbl_uart_note = QLabel("PA9 (TX phổ RTA) · PA10 (RX lệnh & âm thanh I2S)")
        lbl_uart_note.setObjectName("MutedText")
        lbl_uart_note.setStyleSheet(f"color: {PALETTE['dim']}; font-size: 11px;")
        col_data.addWidget(lbl_uart_note)
        lay.addLayout(col_data)

        row_conn = QHBoxLayout()
        row_conn.setSpacing(8)
        btn_scan = LiquidGlassButton("Quét cổng")
        btn_scan.clicked.connect(self.refresh_ports)
        self.btn_connect = LiquidGlassButton("Kết nối thiết bị", variant="primary")
        self.btn_connect.clicked.connect(self._on_connect_click)
        row_conn.addWidget(btn_scan, stretch=2)
        row_conn.addWidget(self.btn_connect, stretch=3)
        lay.addLayout(row_conn)

        self.btn_sim = LiquidGlassButton("Chạy mô phỏng (Demo)")
        self.btn_sim.clicked.connect(self.sim_requested.emit)
        lay.addWidget(self.btn_sim)

        lay.addSpacing(4)
        lay.addWidget(_make_hairline())
        lay.addSpacing(4)

        lay.addWidget(QLabel("Lệnh phần cứng STM32", objectName="PanelTitle"))

        self.btn_stream = LiquidGlassButton("Tạm dừng / Tiếp tục thu  [S]")
        self.btn_stream.clicked.connect(lambda: self.cmd_requested.emit('S'))
        lay.addWidget(self.btn_stream)

        self.btn_err = LiquidGlassButton("Bơm lỗi kiểm tra chẵn lẻ  [E]", variant="danger")
        self.btn_err.clicked.connect(lambda: self.cmd_requested.emit('E'))
        lay.addWidget(self.btn_err)

        fs_col = QVBoxLayout()
        fs_col.setSpacing(6)
        fs_col.addWidget(QLabel("Tần số lấy mẫu bộ định thời TIM3", objectName="SectionTitle"))
        fs_row = QHBoxLayout()
        fs_row.setSpacing(8)
        for fs_val, lbl, cmd in [(10000, "10 kHz", '1'), (20000, "20 kHz", '2'), (40000, "40 kHz", '4')]:
            b = LiquidGlassButton(lbl)
            b.clicked.connect(lambda _, c=cmd: self.cmd_requested.emit(c))
            self._fs_buttons[fs_val] = b
            fs_row.addWidget(b)
        fs_col.addLayout(fs_row)
        lay.addLayout(fs_col)

        lay.addStretch()
        return w

    @staticmethod
    def _add_slider_block(
        parent: QVBoxLayout, title: str, val_text: str, min_v: int, max_v: int, init_v: int
    ) -> tuple[QLabel, QSlider]:
        blk = QVBoxLayout()
        blk.setSpacing(4)
        top = QHBoxLayout()
        lbl_name = QLabel(title, objectName="SectionTitle")
        lbl_val = QLabel(val_text)
        lbl_val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl_val.setStyleSheet(
            f"font-family: {FONT_MONO}; font-size: 12px; font-weight: 600; color: {PALETTE['ink']};"
        )
        top.addWidget(lbl_name)
        top.addStretch()
        top.addWidget(lbl_val)
        blk.addLayout(top)

        sld = QSlider(Qt.Orientation.Horizontal)
        sld.setRange(min_v, max_v)
        sld.setValue(init_v)
        blk.addWidget(sld)
        parent.addLayout(blk)
        return lbl_val, sld

    def _build_dsp_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(12)

        hdr = QHBoxLayout()
        hdr.addWidget(QLabel("Độ nhạy & dải động phổ", objectName="PanelTitle"))
        hdr.addStretch()
        btn_reset_dsp = LiquidGlassButton("Mặc định", variant="compact")
        btn_reset_dsp.clicked.connect(self._reset_dsp_defaults)
        hdr.addWidget(btn_reset_dsp)
        lay.addLayout(hdr)

        self.val_gain, self.sld_gain = self._add_slider_block(
            lay, "Khuếch đại đầu vào (Pre-amp)", "+0 dB", -18, 30, 0
        )
        self.val_tilt, self.sld_tilt = self._add_slider_block(
            lay, "Bù nghiêng dải cao (Tilt)", "+0.0 dB/oct", 0, 60, 0
        )
        self.val_min, self.sld_min = self._add_slider_block(
            lay, "Sàn nhiễu (Waterfall floor)", "-85 dB", -115, -45, -85
        )
        self.val_max, self.sld_max = self._add_slider_block(
            lay, "Trần hiển thị (Waterfall ceiling)", "-10 dB", -40, 10, -10
        )
        self.val_smooth, self.sld_smooth = self._add_slider_block(
            lay, "Làm mượt Gaussian (Sigma)", "1.8", 0, 30, 18
        )

        lay.addSpacing(2)
        lay.addWidget(_make_hairline())
        lay.addSpacing(2)

        lay.addWidget(QLabel("Thuật toán phân tích", objectName="PanelTitle"))

        self.chk_dual_res = QCheckBox("Dual-resolution FFT (8192 / 2048)")
        self.chk_dual_res.setChecked(True)
        lay.addWidget(self.chk_dual_res)

        self.chk_a_weight = QCheckBox("Đặc tuyến A-Weighting (IEC 61672)")
        self.chk_a_weight.setChecked(False)
        lay.addWidget(self.chk_a_weight)

        self.chk_peak = QCheckBox("Giữ đường đỉnh phổ (Peak hold)")
        self.chk_peak.setChecked(True)
        lay.addWidget(self.chk_peak)

        self.btn_mic_comp = LiquidGlassButton("Bù đáp tuyến")
        self.btn_mic_comp.setCheckable(True)
        self.btn_mic_comp.setChecked(False)
        self.btn_mic_comp.setToolTip(
            "Nâng nhẹ dải Sub-bass (< 160 Hz) và dải siêu cao (> 7.5 kHz) bị suy hao trên module micro MAX9814"
        )
        self.btn_mic_comp.toggled.connect(self._on_mic_comp_toggled)
        lay.addWidget(self.btn_mic_comp)

        for s in (self.sld_gain, self.sld_tilt, self.sld_min, self.sld_max, self.sld_smooth):
            s.valueChanged.connect(self._emit_dsp)
        self.chk_dual_res.toggled.connect(self._emit_dsp)
        self.chk_a_weight.toggled.connect(self._emit_dsp)
        self.chk_peak.toggled.connect(self._emit_dsp)

        lay.addStretch()
        return w

    def _on_mic_comp_toggled(self, checked: bool) -> None:
        self.btn_mic_comp.set_active(checked, animate=True)
        self._emit_dsp()

    def _reset_dsp_defaults(self) -> None:
        for w_ctrl in (
            self.sld_gain, self.sld_tilt, self.sld_min, self.sld_max,
            self.sld_smooth, self.chk_dual_res, self.chk_a_weight, self.chk_peak,
            self.btn_mic_comp,
        ):
            w_ctrl.blockSignals(True)
        self.sld_gain.setValue(0)
        self.sld_tilt.setValue(0)
        self.sld_min.setValue(-85)
        self.sld_max.setValue(-10)
        self.sld_smooth.setValue(18)
        self.chk_dual_res.setChecked(True)
        self.chk_a_weight.setChecked(False)
        self.chk_peak.setChecked(True)
        self.btn_mic_comp.setChecked(False)
        self.btn_mic_comp.set_active(False, animate=True)
        for w_ctrl in (
            self.sld_gain, self.sld_tilt, self.sld_min, self.sld_max,
            self.sld_smooth, self.chk_dual_res, self.chk_a_weight, self.chk_peak,
            self.btn_mic_comp,
        ):
            w_ctrl.blockSignals(False)
        self._emit_dsp()

    @staticmethod
    def _add_spec_row(parent: QVBoxLayout, key: str, val: str, with_rule: bool = True) -> QLabel:
        row = QHBoxLayout()
        row.setContentsMargins(0, 4, 0, 4)
        k = QLabel(key, objectName="SectionTitle")
        v = QLabel(val)
        v.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        v.setStyleSheet(
            f"font-family: {FONT_MONO}; font-size: 12px; font-weight: 600; color: {PALETTE['ink']};"
        )
        row.addWidget(k)
        row.addStretch()
        row.addWidget(v)
        parent.addLayout(row)
        if with_rule:
            parent.addWidget(_make_hairline())
        return v

    def _build_telemetry_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(8)

        hdr = QHBoxLayout()
        hdr.addWidget(QLabel("Tỉ lệ lỗi khung truyền", objectName="PanelTitle"))
        hdr.addStretch()
        self.lbl_link_badge = QLabel("NOMINAL")
        self.lbl_link_badge.setStyleSheet(
            f"font-family: {FONT_MONO}; font-size: 11px; font-weight: 600; "
            f"color: {PALETTE['ok']}; background-color: {PALETTE['ok_bg']}; "
            f"border: 1px solid {PALETTE['ok_bd']}; border-radius: 4px; padding: 2px 6px;"
        )
        hdr.addWidget(self.lbl_link_badge)
        lay.addLayout(hdr)

        self.lbl_err_rate = QLabel("0.000%")
        self.lbl_err_rate.setStyleSheet(
            f"font-size: 26px; font-weight: 600; letter-spacing: -0.5px; "
            f"font-family: {FONT_MONO}; color: {PALETTE['ink']};"
        )
        lay.addWidget(self.lbl_err_rate)
        lay.addWidget(_make_hairline())

        rows_link = QVBoxLayout()
        rows_link.setSpacing(2)
        self.lbl_good = self._add_spec_row(rows_link, "Khung CRC-32 hợp lệ", "0")
        self.lbl_crc_err = self._add_spec_row(rows_link, "Lỗi CRC / Parity", "0")
        self.lbl_lost = self._add_spec_row(rows_link, "Mất gói (SeqID)", "0")
        self.lbl_resync = self._add_spec_row(rows_link, "Byte đồng bộ lại", "0")
        self.lbl_fps = self._add_spec_row(rows_link, "Thông lượng", "0.0 FPS · 0.0 KB/s", with_rule=False)
        lay.addLayout(rows_link)

        btn_rst = LiquidGlassButton("Đặt lại bộ đếm lỗi")
        btn_rst.clicked.connect(self.reset_stats_req.emit)
        lay.addWidget(btn_rst)

        lay.addSpacing(6)
        lay.addWidget(_make_hairline())
        lay.addSpacing(4)

        lay.addWidget(QLabel("Vi điều khiển STM32F103", objectName="PanelTitle"))
        rows_mcu = QVBoxLayout()
        rows_mcu.setSpacing(2)
        self.lbl_fs = self._add_spec_row(rows_mcu, "Tần số lấy mẫu Fs", "--- Hz")
        self.lbl_ovr = self._add_spec_row(rows_mcu, "Tràn bộ đệm DMA1", "0")
        self.lbl_up = self._add_spec_row(rows_mcu, "Thời gian chạy (SysTick)", "00:00:00.0")
        self.lbl_stream = self._add_spec_row(rows_mcu, "Bộ định thời TIM3", "---")
        self.lbl_parity = self._add_spec_row(rows_mcu, "Cấu hình Parity TX", "---", with_rule=False)
        lay.addLayout(rows_mcu)

        lay.addStretch()
        return w

    def refresh_ports(self) -> None:
        all_ports = [p.device for p in serial.tools.list_ports.comports()]
        cu_ports = [p for p in all_ports if "/dev/cu." in p and "Bluetooth" not in p]
        ports = cu_ports if cu_ports else all_ports

        prev = self.cb_data.currentText()
        self.cb_data.clear()
        for p in ports:
            self.cb_data.addItem(p)
        idx = self.cb_data.findText(prev)
        if idx >= 0:
            self.cb_data.setCurrentIndex(idx)

    def _on_connect_click(self) -> None:
        self.connect_requested.emit(self.cb_data.currentText())

    def _emit_dsp(self) -> None:
        gain = float(self.sld_gain.value())
        tilt = self.sld_tilt.value() / 10.0
        min_db = float(self.sld_min.value())
        max_db = float(self.sld_max.value())
        sigma = self.sld_smooth.value() / 10.0

        sign = "+" if gain >= 0 else ""
        self.val_gain.setText(f"{sign}{int(gain)} dB")
        self.val_tilt.setText(f"+{tilt:.1f} dB/oct")
        self.val_min.setText(f"{int(min_db)} dB")
        self.val_max.setText(f"{int(max_db)} dB")
        self.val_smooth.setText(f"{sigma:.1f}")

        self.dsp_changed.emit(
            gain, min_db, max_db, sigma, tilt,
            self.chk_a_weight.isChecked(),
            self.chk_peak.isChecked(),
            self.chk_dual_res.isChecked(),
            self.btn_mic_comp.isChecked(),
        )

    def set_i2s_playing(self, playing: bool) -> None:
        self._is_i2s_playing = playing
        self.recorder.set_stm32_playing(playing)
        cmd_enabled = not playing
        self.btn_stream.setEnabled(cmd_enabled)
        self.btn_err.setEnabled(cmd_enabled)
        for b in self._fs_buttons.values():
            b.setEnabled(cmd_enabled)

    def set_connection_state(self, running: bool, is_sim: bool) -> None:
        self._is_running = running
        self.recorder.set_connection_state(running)
        if not running:
            self.set_i2s_playing(False)
        if running:
            self.btn_connect.setText("Ngắt kết nối" if not is_sim else "Kết nối thiết bị")
            self.btn_sim.setText("Dừng mô phỏng" if is_sim else "Chạy mô phỏng (Demo)")
            self.btn_connect.setEnabled(not is_sim)
            self.btn_sim.setEnabled(is_sim)
            _set_btn_active(self.btn_sim, is_sim)
        else:
            self.btn_connect.setText("Kết nối thiết bị")
            self.btn_sim.setText("Chạy mô phỏng (Demo)")
            self.btn_connect.setEnabled(True)
            self.btn_sim.setEnabled(True)
            _set_btn_active(self.btn_sim, False)
            self._last_active_fs = -1
            for b in self._fs_buttons.values():
                _set_btn_active(b, False)

    def update_telemetry(self, snap: TelemetrySnapshot) -> float:
        total = snap.good_frames + snap.crc_err_frames + snap.lost_frames
        err_rate = ((snap.crc_err_frames + snap.lost_frames) / total * 100.0) if total > 0 else 0.0

        self.lbl_err_rate.setText(f"{err_rate:.3f}%")
        err_tier = 0 if err_rate < 0.01 else (1 if err_rate < 1.0 else 2)
        if err_tier != self._last_err_tier:
            self._last_err_tier = err_tier
            if err_tier == 0:
                rate_color = PALETTE["ink"]
                badge_txt, badge_fg, badge_bg, badge_bd = (
                    "NOMINAL", PALETTE["ok"], PALETTE["ok_bg"], PALETTE["ok_bd"]
                )
            elif err_tier == 1:
                rate_color = PALETTE["warn"]
                badge_txt, badge_fg, badge_bg, badge_bd = (
                    "DEGRADED", PALETTE["warn"], PALETTE["warn_bg"], PALETTE["warn_bd"]
                )
            else:
                rate_color = PALETTE["err"]
                badge_txt, badge_fg, badge_bg, badge_bd = (
                    "CRC FAULT", PALETTE["err"], PALETTE["err_bg"], PALETTE["err_bd"]
                )
            self.lbl_err_rate.setStyleSheet(
                f"font-size: 26px; font-weight: 600; letter-spacing: -0.5px; "
                f"font-family: {FONT_MONO}; color: {rate_color};"
            )
            self.lbl_link_badge.setText(badge_txt)
            self.lbl_link_badge.setStyleSheet(
                f"font-family: {FONT_MONO}; font-size: 11px; font-weight: 600; "
                f"color: {badge_fg}; background-color: {badge_bg}; "
                f"border: 1px solid {badge_bd}; border-radius: 4px; padding: 2px 6px;"
            )

        self.lbl_good.setText(f"{snap.good_frames:,}")
        self.lbl_crc_err.setText(f"{snap.crc_err_frames:,}")
        self.lbl_lost.setText(f"{snap.lost_frames:,}")
        self.lbl_resync.setText(f"{snap.resync_bytes:,}")
        self.lbl_fps.setText(f"{snap.fps:.1f} FPS · {snap.kbps:.1f} KB/s")

        self.lbl_fs.setText(f"{snap.fs_hz:,} Hz")
        self.lbl_ovr.setText(f"{snap.dma_overrun}")
        ovr_zero = snap.dma_overrun == 0
        if ovr_zero != self._last_ovr_zero:
            self._last_ovr_zero = ovr_zero
            ovr_color = PALETTE["ok"] if ovr_zero else PALETTE["err"]
            self.lbl_ovr.setStyleSheet(
                f"font-family: {FONT_MONO}; font-size: 12px; font-weight: 600; color: {ovr_color};"
            )

        s, rem_ms = divmod(snap.uptime_ms, 1000)
        m, s = divmod(s, 60)
        h, m = divmod(m, 60)
        self.lbl_up.setText(f"{h:02d}:{m:02d}:{s:02d}.{rem_ms // 100}")

        stream_on = bool(snap.status_flags & RTA_FLAG_STREAM_EN)
        if stream_on != self._last_stream_on:
            self._last_stream_on = stream_on
            self.lbl_stream.setText("RUNNING" if stream_on else "PAUSED")
            self.lbl_stream.setStyleSheet(
                f"font-family: {FONT_MONO}; font-size: 12px; font-weight: 600; "
                f"color: {PALETTE['ok'] if stream_on else PALETTE['warn']};"
            )

        parity_inj = bool(snap.status_flags & RTA_FLAG_PARITY_ERR)
        if parity_inj != self._last_parity_inj:
            self._last_parity_inj = parity_inj
            self.lbl_parity.setText("ODD (INJECT)" if parity_inj else "EVEN (8E1)")
            self.lbl_parity.setStyleSheet(
                f"font-family: {FONT_MONO}; font-size: 12px; font-weight: 600; "
                f"color: {PALETTE['err'] if parity_inj else PALETTE['accent']};"
            )

        if self._is_running and snap.fs_hz != self._last_active_fs:
            self._last_active_fs = snap.fs_hz
            for fs_val, btn in self._fs_buttons.items():
                _set_btn_active(btn, snap.fs_hz == fs_val)

        return err_rate