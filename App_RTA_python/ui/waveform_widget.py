import numpy as np
from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush
from PyQt6.QtWidgets import QFrame, QWidget, QVBoxLayout, QHBoxLayout, QLabel

from config import WAVEFORM_BARS, PALETTE


class _EnvelopeCanvas(QWidget):
    """Vẽ trực tiếp 220 cột bao sóng bằng QPainter thuần (< 0.15 ms/khung ở 60 FPS)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        self._peak: list[float] = [0.014] * WAVEFORM_BARS
        self._rms: list[float] = [0.011] * WAVEFORM_BARS

        self._bg_color = QColor(PALETTE["well"])
        self._border_pen = QPen(QColor(PALETTE["hairline"]), 1.0)
        self._guide_pen = QPen(QColor(27, 36, 44, 24), 1.0, Qt.PenStyle.DotLine)
        self._zero_pen = QPen(QColor(PALETTE["hairline"]), 1.0)
        self._peak_brush = QBrush(QColor(11, 116, 155, 68))
        self._rms_brush = QBrush(QColor(14, 110, 125, 215))

    def set_levels(self, env_peak: np.ndarray, env_rms: np.ndarray) -> None:
        self._peak = np.maximum(env_peak, 0.014).tolist()
        self._rms = np.maximum(env_rms, 0.011).tolist()
        self.update()

    def paintEvent(self, event) -> None:
        del event
        w = self.width()
        h = self.height()
        if w <= 4 or h <= 4:
            return

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)

        p.fillRect(0, 0, w, h, self._bg_color)
        p.setPen(self._border_pen)
        p.drawRect(0, 0, w - 1, h - 1)

        pad_x = 8.0
        pad_y = 5.0
        inner_w = max(8.0, w - 2.0 * pad_x)
        inner_h = max(8.0, h - 2.0 * pad_y)
        mid_y = pad_y + inner_h * 0.5
        half_h = inner_h * 0.48

        p.setPen(self._guide_pen)
        q_off = int(half_h * 0.5)
        p.drawLine(int(pad_x), int(mid_y - q_off), int(w - pad_x), int(mid_y - q_off))
        p.drawLine(int(pad_x), int(mid_y + q_off), int(w - pad_x), int(mid_y + q_off))
        p.setPen(self._zero_pen)
        p.drawLine(int(pad_x), int(mid_y), int(w - pad_x), int(mid_y))

        n = len(self._peak)
        if n > 0:
            step = inner_w / float(n)
            bar_w = max(1.2, step * 0.64)
            half_bw = bar_w * 0.5
            p.setPen(Qt.PenStyle.NoPen)

            p.setBrush(self._peak_brush)
            for i, p_val in enumerate(self._peak):
                cx = pad_x + (i + 0.5) * step
                ph = p_val * half_h
                p.drawRect(QRectF(cx - half_bw, mid_y - ph, bar_w, 2.0 * ph))

            p.setBrush(self._rms_brush)
            for i, r_val in enumerate(self._rms):
                cx = pad_x + (i + 0.5) * step
                rh = r_val * half_h
                p.drawRect(QRectF(cx - half_bw, mid_y - rh, bar_w, 2.0 * rh))

        p.end()


class WaveformWidget(QFrame):
    def __init__(self):
        super().__init__(objectName="Card")
        self.setFixedHeight(132)
        self._build_ui()

    def _build_ui(self) -> None:
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 8, 14, 10)
        lay.setSpacing(6)

        hdr = QHBoxLayout()
        hdr.setSpacing(8)
        hdr.addWidget(QLabel("Bao sóng biên độ đầu vào", objectName="PanelTitle"))
        hdr.addWidget(QLabel("·  MAX9814 ADC 12-bit  ·  HPF 18 Hz", objectName="MutedText"))
        hdr.addStretch()

        self.lbl_rms = QLabel("RMS  --- dBFS", objectName="ReadoutChip")
        hdr.addWidget(self.lbl_rms)

        self.lbl_dc = QLabel("DC Bias  --- V (----)", objectName="ReadoutChip")
        hdr.addWidget(self.lbl_dc)
        lay.addLayout(hdr)

        self.canvas = _EnvelopeCanvas(self)
        lay.addWidget(self.canvas, stretch=1)

    def update_waveform(
        self,
        env_peak: np.ndarray,
        env_rms: np.ndarray,
        rms_dbfs: float,
        dc_bias_raw: float,
    ) -> None:
        dc_volt = (dc_bias_raw / 4095.0) * 3.3
        self.lbl_rms.setText(f"RMS  {rms_dbfs:5.1f} dBFS")
        self.lbl_dc.setText(f"DC Bias  {dc_volt:.2f} V ({int(dc_bias_raw):4d})")
        self.canvas.set_levels(env_peak, env_rms)