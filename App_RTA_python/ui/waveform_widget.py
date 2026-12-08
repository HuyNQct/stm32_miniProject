import numpy as np
import pyqtgraph as pg
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel

from config import WAVEFORM_BARS, PALETTE


class WaveformWidget(QFrame):
    """Bao sóng biên độ thu âm cuộn từ phải sang trái (Peak + RMS đối xứng)."""
    def __init__(self):
        super().__init__(objectName="Card")
        self.setFixedHeight(132)
        self.x_idx = np.arange(WAVEFORM_BARS, dtype=np.float64)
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

        self.plot = pg.PlotWidget(background=PALETTE["well"])
        self.plot.setYRange(-1.05, 1.05, padding=0)
        self.plot.setXRange(-0.6, WAVEFORM_BARS - 0.4, padding=0)
        self.plot.hideAxis("bottom")
        self.plot.hideAxis("left")
        self.plot.setMouseEnabled(x=False, y=False)
        self.plot.hideButtons()
        self.plot.plotItem.setContentsMargins(2, 2, 2, 2)

        # Đường tham chiếu biên độ 50% và trục không trung tâm
        guide_pen = pg.mkPen((18, 33, 43, 28), width=1, style=Qt.PenStyle.DotLine)
        self.plot.addItem(pg.InfiniteLine(pos=0.5, angle=0, movable=False, pen=guide_pen))
        self.plot.addItem(pg.InfiniteLine(pos=-0.5, angle=0, movable=False, pen=guide_pen))
        self.plot.addItem(pg.InfiniteLine(pos=0.0, angle=0, movable=False, pen=pg.mkPen(PALETTE["hairline"], width=1)))

        zeros = np.full(WAVEFORM_BARS, 0.014)
        self.peak_bars = pg.BarGraphItem(
            x=self.x_idx,
            y0=-zeros,
            height=2.0 * zeros,
            width=0.64,
            brush=pg.mkBrush(56, 189, 248, 92),
            pen=None,
        )
        self.rms_bars = pg.BarGraphItem(
            x=self.x_idx,
            y0=-zeros,
            height=2.0 * zeros,
            width=0.64,
            brush=pg.mkBrush(10, 122, 143, 225),
            pen=None,
        )
        self.plot.addItem(self.peak_bars)
        self.plot.addItem(self.rms_bars)
        lay.addWidget(self.plot)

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

        p_h = np.maximum(env_peak, 0.014)
        r_h = np.maximum(env_rms, 0.011)
        self.peak_bars.setOpts(y0=-p_h, height=2.0 * p_h)
        self.rms_bars.setOpts(y0=-r_h, height=2.0 * r_h)