import numpy as np
import pyqtgraph as pg
from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel

from config import (
    N_LOG_BINS, WATERFALL_ROWS, LOG_FREQS,
    MAJOR_TICK_FREQS, GRID_LINES_FREQS, SPECTROID_POS, SPECTROID_COLORS,
    PALETTE
)
from dsp import SpectrumProcessor
from ui.liquid_widgets import LiquidGlassButton


class SpectrumWidget(QFrame):
    def __init__(self):
        super().__init__(objectName="Card")
        self.processor = SpectrumProcessor()

        self.min_db = -85.0
        self.max_db = -10.0
        self.preamp_db = 0.0
        self.tilt_db_oct = 0.0
        self.use_a_weight = False
        self.show_peak_hold = True
        self.use_dual_res = True
        self.use_mic_comp = False
        self.is_frozen = False

        self.x_bins = np.arange(N_LOG_BINS, dtype=np.float64)
        self.spec_smooth = np.full(N_LOG_BINS, self.min_db, dtype=np.float64)
        self._target_db = np.full(N_LOG_BINS, self.min_db, dtype=np.float64)
        self._has_data = False
        self.peak_hold = np.full(N_LOG_BINS, self.min_db, dtype=np.float64)
        self.wf_buf = np.full((N_LOG_BINS, WATERFALL_ROWS), self.min_db, dtype=np.float32)

        self._bass_mask = LOG_FREQS <= 250.0
        self._mid_mask = (LOG_FREQS > 250.0) & (LOG_FREQS <= 2500.0)
        self._high_mask = LOG_FREQS > 2500.0
        self.band_energy = (0.0, 0.0, 0.0)

        self._cmap = pg.ColorMap(pos=SPECTROID_POS, color=SPECTROID_COLORS)
        self._lut = self._cmap.getLookupTable(nPts=256, alpha=True).astype(np.uint8)
        self._wf_rgba = np.empty((N_LOG_BINS, WATERFALL_ROWS, 4), dtype=np.uint8)
        self._wf_rgba[:] = self._lut[0]
        self._last_frame_id = -1

        self._build_ui()

    @staticmethod
    def _freq_to_x(freq_hz: float) -> float:
        f = float(np.clip(freq_hz, 20.0, 20000.0))
        return float((np.log10(f) - np.log10(20.0)) / (np.log10(20000.0) - np.log10(20.0)) * (N_LOG_BINS - 1))

    @staticmethod
    def _x_to_freq(x_val: float) -> float:
        ratio = float(np.clip(x_val / (N_LOG_BINS - 1), 0.0, 1.0))
        return float(20.0 * (1000.0 ** ratio))

    @staticmethod
    def _style_plot_axes(plot: pg.PlotWidget, axis_font: QFont) -> None:
        axis_pen = pg.mkPen(PALETTE["hairline"], width=1)
        text_pen = pg.mkPen(PALETTE["muted"])
        for side in ("left", "bottom"):
            ax = plot.getAxis(side)
            ax.setPen(axis_pen)
            ax.setTextPen(text_pen)
            ax.setStyle(tickFont=axis_font, tickTextOffset=6)
        plot.getAxis("left").setWidth(46)
        plot.plotItem.setContentsMargins(4, 6, 8, 2)

    def _build_ui(self) -> None:
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 12)
        lay.setSpacing(8)

        hdr = QHBoxLayout()
        hdr.setSpacing(8)
        hdr.addWidget(QLabel("Phổ tần số & thác nước", objectName="PanelTitle"))

        self.lbl_mode = QLabel("·  Dual-FFT", objectName="MutedText")
        hdr.addWidget(self.lbl_mode)
        hdr.addStretch()

        self.lbl_peak_chip = QLabel("Peak  --- Hz · --- dB", objectName="ReadoutChip")
        hdr.addWidget(self.lbl_peak_chip)

        self.lbl_cursor = QLabel("Con trỏ  --- Hz · --- dB", objectName="ReadoutChip")
        hdr.addWidget(self.lbl_cursor)

        self.btn_freeze = LiquidGlassButton("Giữ hình", variant="compact")
        self.btn_freeze.clicked.connect(self._toggle_freeze)
        hdr.addWidget(self.btn_freeze)

        btn_clr = LiquidGlassButton("Xóa đỉnh", variant="compact")
        btn_clr.clicked.connect(self.reset_peak)
        hdr.addWidget(btn_clr)
        lay.addLayout(hdr)

        axis_font = QFont("Menlo", 10)
        axis_font.setStyleHint(QFont.StyleHint.Monospace)

        log_ticks = [
            (self._freq_to_x(f), f"{f // 1000}k" if f >= 1000 else f"{f}")
            for f in MAJOR_TICK_FREQS
        ]

        self.spec_plot = pg.PlotWidget(background=PALETTE["well"])
        self.spec_plot.viewport().setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        self._style_plot_axes(self.spec_plot, axis_font)
        self.spec_plot.setYRange(self.min_db, self.max_db, padding=0)
        self.spec_plot.setXRange(0, N_LOG_BINS - 1, padding=0)
        self.spec_plot.setLabel("left", "dBFS", color=PALETTE["muted"])
        self.spec_plot.showGrid(x=False, y=True, alpha=0.22)
        self.spec_plot.getAxis("bottom").setTicks([log_ticks])
        self.spec_plot.setMouseEnabled(x=False, y=False)
        self.spec_plot.hideButtons()

        for f in GRID_LINES_FREQS:
            is_decade = f in (100, 1000, 10000)
            pen = pg.mkPen((27, 36, 44, 46 if is_decade else 18), width=1)
            self.spec_plot.addItem(pg.InfiniteLine(pos=self._freq_to_x(f), angle=90, movable=False, pen=pen))

        self.peak_curve = self.spec_plot.plot(
            pen=pg.mkPen(color=PALETTE["peak"], width=1.25),
            antialias=False,
        )
        self.spec_curve = self.spec_plot.plot(
            pen=pg.mkPen(color=PALETTE["trace"], width=1.6),
            fillLevel=self.min_db,
            brush=pg.mkBrush(11, 116, 155, 34),
            antialias=False,
        )

        self.peak_dot = pg.ScatterPlotItem(
            size=7,
            symbol="o",
            pen=pg.mkPen("#C2690A", width=1.8),
            brush=pg.mkBrush(236, 239, 243, 240),
        )
        self.spec_plot.addItem(self.peak_dot)

        self.peak_text = pg.TextItem(color=PALETTE["ink"], anchor=(0.5, 1.0))
        self.peak_text.setFont(axis_font)
        self.peak_text.setZValue(20)
        self.spec_plot.addItem(self.peak_text)

        cross_pen = pg.mkPen((27, 36, 44, 100), width=1, style=Qt.PenStyle.DashLine)
        self.v_line = pg.InfiniteLine(angle=90, movable=False, pen=cross_pen)
        self.h_line = pg.InfiniteLine(angle=0, movable=False, pen=cross_pen)
        self.v_line.setVisible(False)
        self.h_line.setVisible(False)
        self.spec_plot.addItem(self.v_line, ignoreBounds=True)
        self.spec_plot.addItem(self.h_line, ignoreBounds=True)
        self.spec_plot.scene().sigMouseMoved.connect(self._on_spec_mouse_moved)
        lay.addWidget(self.spec_plot, stretch=9)

        self.wf_plot = pg.PlotWidget(background=PALETTE["well"])
        self.wf_plot.viewport().setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        self._style_plot_axes(self.wf_plot, axis_font)
        self.wf_plot.setXRange(0, N_LOG_BINS - 1, padding=0)
        self.wf_plot.setYRange(-WATERFALL_ROWS, 0, padding=0)
        self.wf_plot.setLabel("left", "History", color=PALETTE["muted"])
        self.wf_plot.getAxis("bottom").setTicks([log_ticks])
        self.wf_plot.getAxis("left").setTicks([[(-8, "0s"), (-65, "-1s"), (-130, "-2s"), (-192, "-3s")]])
        self.wf_plot.setMouseEnabled(x=False, y=False)
        self.wf_plot.hideButtons()
        self.wf_plot.setXLink(self.spec_plot)

        self.wf_img = pg.ImageItem()
        self.wf_img.setImage(self._wf_rgba, autoLevels=False)
        self.wf_img.setRect(QRectF(0, -WATERFALL_ROWS, N_LOG_BINS - 1, WATERFALL_ROWS))
        self.wf_plot.addItem(self.wf_img)

        for f in (100, 500, 1000, 2000, 5000, 10000):
            alpha = 85 if f in (100, 1000, 10000) else 40
            line = pg.InfiniteLine(
                pos=self._freq_to_x(f), angle=90, movable=False, pen=pg.mkPen((27, 36, 44, alpha), width=1)
            )
            line.setZValue(10)
            self.wf_plot.addItem(line)

        self.wf_v_line = pg.InfiniteLine(angle=90, movable=False, pen=cross_pen)
        self.wf_v_line.setZValue(15)
        self.wf_v_line.setVisible(False)
        self.wf_plot.addItem(self.wf_v_line, ignoreBounds=True)
        self.wf_plot.scene().sigMouseMoved.connect(self._on_wf_mouse_moved)

        lay.addWidget(self.wf_plot, stretch=10)

    def _toggle_freeze(self) -> None:
        self.is_frozen = not self.is_frozen
        self.btn_freeze.setText("Tiếp tục" if self.is_frozen else "Giữ hình")
        self.btn_freeze.set_active(self.is_frozen, animate=True)

    def reset_peak(self) -> None:
        self.peak_hold.fill(self.min_db)
        if not self.show_peak_hold:
            self.peak_curve.setData([], [])
        else:
            self.peak_curve.setData(self.x_bins, self.peak_hold)

    def _update_mode_label(self) -> None:
        fft_str = "Dual-FFT" if self.use_dual_res else "Single-FFT"
        comp_str = " · Bù đáp tuyến" if self.use_mic_comp else ""
        weight_str = " · A-Weight" if self.use_a_weight else ""
        self.lbl_mode.setText(f"·  {fft_str}{comp_str}{weight_str}")

    def apply_dsp_settings(
        self,
        preamp_db: float,
        min_db: float,
        max_db: float,
        smooth_sigma: float,
        tilt_db_oct: float,
        a_weight: bool,
        peak_hold: bool,
        dual_res: bool = True,
        mic_comp: bool = False,
    ) -> None:
        self.preamp_db = preamp_db
        self.min_db = min_db
        self.max_db = max(max_db, min_db + 20.0)
        self.tilt_db_oct = tilt_db_oct
        self.use_a_weight = a_weight
        self.show_peak_hold = peak_hold
        self.use_dual_res = dual_res
        self.use_mic_comp = mic_comp
        self.processor.set_smoothing(smooth_sigma)

        self.spec_plot.setYRange(self.min_db, self.max_db, padding=0)
        self.spec_plot.setLabel("left", "dBA" if self.use_a_weight else "dBFS", color=PALETTE["muted"])
        self.spec_curve.setFillLevel(self.min_db)
        self.spec_smooth = np.clip(self.spec_smooth, self.min_db, self.max_db)
        self._target_db = np.clip(self._target_db, self.min_db, self.max_db)
        self.peak_hold = np.maximum(self.peak_hold, self.min_db)
        self._rebuild_waterfall_rgba()
        self._update_mode_label()

    def _rebuild_waterfall_rgba(self) -> None:
        span = max(self.max_db - self.min_db, 10.0)
        idx = np.clip((self.wf_buf - self.min_db) * (255.0 / span), 0, 255).astype(np.uint8)
        self._wf_rgba[:] = self._lut[idx]
        self.wf_img.setImage(self._wf_rgba, autoLevels=False)

    @staticmethod
    def _format_freq(freq_hz: float) -> str:
        return f"{freq_hz / 1000.0:5.2f} kHz" if freq_hz >= 1000.0 else f"{freq_hz:5.1f} Hz"

    def _on_spec_mouse_moved(self, pos) -> None:
        if self.spec_plot.sceneBoundingRect().contains(pos):
            mp = self.spec_plot.plotItem.vb.mapSceneToView(pos)
            x, y = mp.x(), mp.y()
            if 0 <= x <= N_LOG_BINS - 1 and self.min_db <= y <= self.max_db:
                self.v_line.setPos(x)
                self.h_line.setPos(y)
                self.wf_v_line.setPos(x)
                self.v_line.setVisible(True)
                self.h_line.setVisible(True)
                self.wf_v_line.setVisible(True)
                freq = self._x_to_freq(x)
                unit = "dBA" if self.use_a_weight else "dB"
                self.lbl_cursor.setText(f"Con trỏ  {self._format_freq(freq)} · {y:5.1f} {unit}")

    def _on_wf_mouse_moved(self, pos) -> None:
        if self.wf_plot.sceneBoundingRect().contains(pos):
            mp = self.wf_plot.plotItem.vb.mapSceneToView(pos)
            x, y = mp.x(), mp.y()
            if 0 <= x <= N_LOG_BINS - 1 and -WATERFALL_ROWS <= y <= 0:
                self.v_line.setPos(x)
                self.wf_v_line.setPos(x)
                self.v_line.setVisible(True)
                self.h_line.setVisible(False)
                self.wf_v_line.setVisible(True)
                bin_idx = int(np.clip(round(x), 0, N_LOG_BINS - 1))
                row_idx = int(np.clip(WATERFALL_ROWS + int(y), 0, WATERFALL_ROWS - 1))
                db_val = float(self.wf_buf[bin_idx, row_idx])
                freq = self._x_to_freq(x)
                unit = "dBA" if self.use_a_weight else "dB"
                self.lbl_cursor.setText(f"Con trỏ  {self._format_freq(freq)} · {db_val:5.1f} {unit}")

    def update_spectrum(self, samples: np.ndarray, fs_hz: int, frame_id: int) -> None:
        if self.is_frozen:
            return

        raw_db = self.processor.compute_log_spectrum(
            samples, fs_hz, self.preamp_db, self.tilt_db_oct, self.use_a_weight,
            self.min_db, self.use_dual_res, self.use_mic_comp
        )
        clipped = np.clip(raw_db, self.min_db, self.max_db)
        self._target_db = clipped
        self._has_data = True

        self.step_animation()

        if frame_id != self._last_frame_id:
            self._last_frame_id = frame_id
            span = max(self.max_db - self.min_db, 10.0)
            self.wf_buf[:, :-1] = self.wf_buf[:, 1:]
            self.wf_buf[:, -1] = clipped
            col_idx = np.clip((clipped - self.min_db) * (255.0 / span), 0, 255).astype(np.uint8)
            self._wf_rgba[:, :-1, :] = self._wf_rgba[:, 1:, :]
            self._wf_rgba[:, -1, :] = self._lut[col_idx]
            self.wf_img.setImage(self._wf_rgba, autoLevels=False)

    def step_animation(self) -> None:
        """Nội suy đường phổ liên tục ở 60 FPS kể cả giữa các khung UART (10/20 kHz)."""
        if not self._has_data or self.is_frozen:
            return

        target = self._target_db
        rising = target > self.spec_smooth
        self.spec_smooth = np.where(
            rising,
            0.55 * target + 0.45 * self.spec_smooth,
            0.24 * target + 0.76 * self.spec_smooth,
        )
        self.peak_hold = np.maximum(self.peak_hold - 0.06, self.spec_smooth)

        span = max(self.max_db - self.min_db, 10.0)
        norm_spec = np.clip((self.spec_smooth - self.min_db) / span, 0.0, 1.0)
        bass_e = min(1.0, float(np.mean(norm_spec[self._bass_mask])) * 1.4)
        mid_e = min(1.0, float(np.mean(norm_spec[self._mid_mask])) * 1.4)
        high_e = min(1.0, float(np.mean(norm_spec[self._high_mask])) * 1.4)
        self.band_energy = (bass_e, mid_e, high_e)

        self.spec_curve.setData(self.x_bins, self.spec_smooth)
        if self.show_peak_hold:
            self.peak_curve.setData(self.x_bins, self.peak_hold)
        else:
            self.peak_curve.setData([], [])

        pk_idx = int(np.argmax(self.spec_smooth))
        pk_db = float(self.spec_smooth[pk_idx])
        pk_freq = float(LOG_FREQS[pk_idx])
        self.peak_dot.setData([pk_idx], [pk_db])

        freq_short = f"{pk_freq / 1000:.2f} kHz" if pk_freq >= 1000 else f"{pk_freq:.0f} Hz"
        unit = "dBA" if self.use_a_weight else "dB"
        self.peak_text.setText(f"{freq_short} · {pk_db:.1f} {unit}")

        if pk_db > self.max_db - 16.0:
            if pk_idx < N_LOG_BINS - 160:
                self.peak_text.setAnchor((0.0, 0.5))
                self.peak_text.setPos(float(pk_idx + 12), pk_db)
            else:
                self.peak_text.setAnchor((1.0, 0.5))
                self.peak_text.setPos(float(pk_idx - 12), pk_db)
        else:
            self.peak_text.setAnchor((0.5, 1.0))
            label_x = float(np.clip(pk_idx, 60, N_LOG_BINS - 65))
            self.peak_text.setPos(label_x, pk_db + 4.5)

        self.lbl_peak_chip.setText(f"Peak  {self._format_freq(pk_freq)} · {pk_db:5.1f} {unit}")