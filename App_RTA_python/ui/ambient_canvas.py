import math
from PyQt6.QtCore import Qt, QPointF, QRectF
from PyQt6.QtGui import QPainter, QColor, QRadialGradient, QLinearGradient, QPen, QPixmap, QImage
from PyQt6.QtWidgets import QWidget


class AmbientCanvasWidget(QWidget):
    """Nền môi trường ánh sáng phản hồi âm thanh tối ưu hiệu năng cao (low-res glow cache + static dot-matrix)."""

    _GLOW_W = 192
    _GLOW_H = 120

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)

        self._enabled = True
        self._phase = 0.65
        self._energy = 0.0
        self._bass = 0.0
        self._mid = 0.0
        self._high = 0.0
        self._prev_energy = 0.0
        self._rings: list[tuple[float, float, int]] = []
        self._frame_div = 0

        self._static_overlay: QPixmap | None = None
        self._ambient_region = None
        self._glow_img = QImage(self._GLOW_W, self._GLOW_H, QImage.Format.Format_RGB32)
        self._render_glow_buffer()

    def set_ambient_enabled(self, enabled: bool) -> None:
        self._enabled = enabled
        if not enabled:
            self._rings.clear()
        self._render_glow_buffer()
        self._update_ambient_only()

    def is_ambient_enabled(self) -> bool:
        return self._enabled

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._ambient_region = None
        self._rebuild_static_overlay()

    def invalidate_mask(self) -> None:
        self._ambient_region = None
        self.update()

    def _compute_ambient_region(self):
        from PyQt6.QtGui import QRegion
        reg = QRegion(self.rect())
        # Trừ phần lõi bên trong của các thẻ con (chừa 10px bo góc) để không bao giờ ép PlotWidget vẽ lại theo nền
        for child in self.children():
            if isinstance(child, QWidget) and child.isVisible():
                r = child.geometry().adjusted(10, 10, -10, -10)
                if r.isValid():
                    reg = reg.subtracted(QRegion(r))
        return reg

    def _update_ambient_only(self) -> None:
        if self._ambient_region is None:
            self._ambient_region = self._compute_ambient_region()
        self.update(self._ambient_region)

    def _rebuild_static_overlay(self) -> None:
        w, h = self.width(), self.height()
        if w <= 0 or h <= 0:
            self._static_overlay = None
            return

        pm = QPixmap(w, h)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)

        # Lưới chấm kiến trúc tĩnh (chỉ vẽ 1 lần khi resize, không chạy vòng lặp mỗi frame)
        step = 28
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(18, 33, 43, 24))
        for x in range(14, w, step):
            for y in range(14, h, step):
                p.drawRect(x, y, 2, 2)

        # Dấu định vị 4 góc
        p.setPen(QPen(QColor(10, 122, 143, 85), 1.2))
        m, arm = 7, 10
        p.drawLine(m, m, m + arm, m)
        p.drawLine(m, m, m, m + arm)
        p.drawLine(w - m, m, w - m - arm, m)
        p.drawLine(w - m, m, w - m, m + arm)
        p.drawLine(m, h - m, m + arm, h - m)
        p.drawLine(m, h - m, m, h - m - arm)
        p.drawLine(w - m, h - m, w - m - arm, h - m)
        p.drawLine(w - m, h - m, w - m, h - m - arm)

        p.end()
        self._static_overlay = pm

    def _render_glow_buffer(self) -> None:
        """Vẽ quầng ánh sáng môi trường lên bộ đệm nhỏ 192x120 (< 0.15 ms) rồi phóng mịn bằng phần cứng."""
        w = float(self._GLOW_W)
        h = float(self._GLOW_H)

        p = QPainter(self._glow_img)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)

        base_grad = QLinearGradient(0.0, 0.0, w, h)
        base_grad.setColorAt(0.0, QColor(237, 244, 250))
        base_grad.setColorAt(0.5, QColor(245, 249, 252))
        base_grad.setColorAt(1.0, QColor(235, 243, 249))
        p.fillRect(0, 0, self._GLOW_W, self._GLOW_H, base_grad)

        t = self._phase if self._enabled else 0.65
        e = self._energy if self._enabled else 0.08
        b = self._bass if self._enabled else 0.06
        m = self._mid if self._enabled else 0.06
        hi = self._high if self._enabled else 0.05

        halos = (
            # Góc trên-trái: Sky Cyan phản hồi dải Mid
            (
                w * (0.14 + 0.08 * math.sin(t * 0.7)),
                h * (0.12 + 0.06 * math.cos(t * 0.55)),
                w * (0.44 + 0.14 * m + 0.08 * e),
                QColor(56, 189, 248, int(56 + 68 * m + 28 * e)),
                QColor(125, 211, 252, int(24 + 30 * m)),
            ),
            # Góc dưới-trái: Acoustic Teal phản hồi dải Bass
            (
                w * (0.24 + 0.08 * math.cos(t * 0.5)),
                h * (0.88 + 0.05 * math.sin(t * 0.65)),
                w * (0.40 + 0.16 * b + 0.06 * e),
                QColor(20, 184, 166, int(48 + 70 * b + 22 * e)),
                QColor(94, 234, 212, int(20 + 28 * b)),
            ),
            # Góc trên-phải: Warm Solar Sand phản hồi năng lượng phòng
            (
                w * (0.86 + 0.06 * math.cos(t * 0.6)),
                h * (0.16 + 0.07 * math.sin(t * 0.45)),
                w * (0.38 + 0.14 * e + 0.08 * b),
                QColor(245, 158, 11, int(40 + 56 * e + 24 * b)),
                QColor(253, 224, 71, int(16 + 22 * e)),
            ),
            # Góc dưới-phải: Glacier Blue phản hồi dải Treble
            (
                w * (0.82 + 0.06 * math.sin(t * 0.85)),
                h * (0.84 + 0.06 * math.cos(t * 0.7)),
                w * (0.38 + 0.12 * hi + 0.08 * e),
                QColor(14, 165, 233, int(42 + 56 * hi + 20 * e)),
                QColor(186, 230, 253, int(18 + 24 * hi)),
            ),
        )

        p.setPen(Qt.PenStyle.NoPen)
        for cx, cy, rad, c_in, c_mid in halos:
            grad = QRadialGradient(QPointF(cx, cy), rad)
            grad.setColorAt(0.0, c_in)
            grad.setColorAt(0.45, c_mid)
            grad.setColorAt(1.0, QColor(c_mid.red(), c_mid.green(), c_mid.blue(), 0))
            p.setBrush(grad)
            p.drawEllipse(QPointF(cx, cy), rad, rad)

        p.end()

    def update_environment(
        self,
        rms_norm: float,
        bass: float = 0.0,
        mid: float = 0.0,
        high: float = 0.0,
        active: bool = False,
    ) -> None:
        if not self._enabled:
            return

        target_e = max(0.0, min(1.0, rms_norm)) if active else 0.0
        target_b = max(0.0, min(1.0, bass)) if active else 0.0
        target_m = max(0.0, min(1.0, mid)) if active else 0.0
        target_h = max(0.0, min(1.0, high)) if active else 0.0

        self._energy = 0.25 * target_e + 0.75 * self._energy
        self._bass = 0.22 * target_b + 0.78 * self._bass
        self._mid = 0.22 * target_m + 0.78 * self._mid
        self._high = 0.22 * target_h + 0.78 * self._high

        delta = self._energy - self._prev_energy
        self._prev_energy = self._energy
        if active and delta > 0.055 and len(self._rings) < 3:
            band_idx = 0 if self._bass >= self._mid else (1 if self._mid >= self._high else 2)
            self._rings.append((0.18, min(0.38, 0.20 + self._energy * 0.25), band_idx))

        self._phase += 0.018 + self._energy * 0.032

        if self._rings:
            next_rings: list[tuple[float, float, int]] = []
            for r, op, b_idx in self._rings:
                nr = r + 0.014 + self._energy * 0.008
                nop = op - 0.009
                if nop > 0.015 and nr < 1.12:
                    next_rings.append((nr, nop, b_idx))
            self._rings = next_rings

        # Vẽ nền ở ~15 FPS (mỗi 2 nhịp GUI 30Hz): chỉ cập nhật vùng lề/khe nền, không ép PlotWidget vẽ lại
        self._frame_div = (self._frame_div + 1) & 1
        if self._frame_div == 0:
            self._render_glow_buffer()
            self._update_ambient_only()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        p.drawImage(self.rect(), self._glow_img)

        if self._enabled and self._rings:
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            w, h = float(self.width()), float(self.height())
            origin = QPointF(w * 0.38, h * 0.48)
            max_r = math.hypot(w, h) * 0.56
            ring_rgb = ((13, 148, 136), (2, 132, 199), (217, 119, 6))
            p.setBrush(Qt.BrushStyle.NoBrush)
            for r_norm, op, b_idx in self._rings:
                rr, gg, bb = ring_rgb[b_idx]
                p.setPen(QPen(QColor(rr, gg, bb, int(op * 150)), 1.3))
                rad = r_norm * max_r
                p.drawEllipse(origin, rad, rad * 0.72)

        if self._static_overlay is not None:
            p.drawPixmap(0, 0, self._static_overlay)

        p.end()
