import math
from PyQt6.QtCore import Qt, QPointF
from PyQt6.QtGui import QPainter, QColor, QRadialGradient, QLinearGradient, QPen, QImage, QRegion
from PyQt6.QtWidgets import QWidget


class AmbientCanvasWidget(QWidget):
    """Lớp nền kính dịu mắt phản hồi âm thanh ở viền cửa sổ, tối ưu vẽ siêu nhẹ cho 60 FPS."""

    _GLOW_W = 96
    _GLOW_H = 60

    def __init__(self, parent=None):
        super().__init__(parent)
        self._glass_mode = False
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)

        self._enabled = True
        self._vis_level = 1.0
        self._phase = 0.65
        self._energy = 0.0
        self._bass = 0.0
        self._mid = 0.0
        self._high = 0.0
        self._frame_div = 0

        self._ambient_region: QRegion | None = None
        self._glow_img = QImage(self._GLOW_W, self._GLOW_H, QImage.Format.Format_ARGB32_Premultiplied)
        self._render_glow_buffer()

    def set_glass_mode(self, enabled: bool) -> None:
        if self._glass_mode == enabled:
            return
        self._glass_mode = enabled
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, not enabled)
        self._ambient_region = None
        self._render_glow_buffer()
        self.update()

    def set_ambient_enabled(self, enabled: bool) -> None:
        self._enabled = enabled
        self._render_glow_buffer()
        self._update_ambient_only()

    def is_ambient_enabled(self) -> bool:
        return self._enabled

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._ambient_region = None

    def invalidate_mask(self) -> None:
        self._ambient_region = None
        self.update()

    def _compute_ambient_region(self) -> QRegion:
        reg = QRegion(self.rect())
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

    def _render_glow_buffer(self) -> None:
        w = float(self._GLOW_W)
        h = float(self._GLOW_H)

        p = QPainter(self._glow_img)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)

        # Nền sương kính trong dịu (nhìn rõ độ mờ Liquid Glass desktop phía sau mà không chói)
        base_alpha = 96 if self._glass_mode else 255
        base_grad = QLinearGradient(0.0, 0.0, w, h)
        base_grad.setColorAt(0.0, QColor(214, 224, 234, base_alpha))
        base_grad.setColorAt(0.5, QColor(222, 231, 240, max(82, base_alpha - 10)))
        base_grad.setColorAt(1.0, QColor(210, 221, 232, base_alpha))
        p.fillRect(0, 0, self._GLOW_W, self._GLOW_H, base_grad)

        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        vis = max(0.0, min(1.0, self._vis_level))
        if vis > 0.01:
            t = self._phase
            e = self._energy
            b = self._bass
            m = self._mid
            hi = self._high

            halos = (
                (
                    w * (0.14 + 0.08 * math.sin(t * 0.7)),
                    h * (0.14 + 0.06 * math.cos(t * 0.55)),
                    w * (0.42 + 0.12 * m + 0.06 * e),
                    QColor(56, 152, 206, int((26 + 42 * m + 18 * e) * vis)),
                    QColor(115, 182, 220, int((11 + 18 * m) * vis)),
                ),
                (
                    w * (0.22 + 0.08 * math.cos(t * 0.5)),
                    h * (0.86 + 0.05 * math.sin(t * 0.65)),
                    w * (0.38 + 0.14 * b + 0.05 * e),
                    QColor(14, 134, 126, int((24 + 44 * b + 16 * e) * vis)),
                    QColor(86, 178, 172, int((10 + 18 * b) * vis)),
                ),
                (
                    w * (0.86 + 0.06 * math.cos(t * 0.6)),
                    h * (0.18 + 0.07 * math.sin(t * 0.45)),
                    w * (0.36 + 0.12 * e + 0.06 * b),
                    QColor(198, 136, 52, int((20 + 34 * e + 14 * b) * vis)),
                    QColor(220, 176, 108, int((8 + 14 * e) * vis)),
                ),
                (
                    w * (0.82 + 0.06 * math.sin(t * 0.85)),
                    h * (0.84 + 0.06 * math.cos(t * 0.7)),
                    w * (0.36 + 0.10 * hi + 0.06 * e),
                    QColor(46, 130, 178, int((20 + 36 * hi + 14 * e) * vis)),
                    QColor(130, 180, 210, int((9 + 15 * hi) * vis)),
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
        target_vis = 1.0 if self._enabled else 0.0
        vis_diff = target_vis - self._vis_level
        if not self._enabled and abs(vis_diff) < 0.005:
            return
        self._vis_level += vis_diff * 0.14
        if abs(target_vis - self._vis_level) < 0.005:
            self._vis_level = target_vis

        target_e = max(0.0, min(1.0, rms_norm)) if active else 0.0
        target_b = max(0.0, min(1.0, bass)) if active else 0.0
        target_m = max(0.0, min(1.0, mid)) if active else 0.0
        target_h = max(0.0, min(1.0, high)) if active else 0.0

        self._energy = 0.14 * target_e + 0.86 * self._energy
        self._bass = 0.12 * target_b + 0.88 * self._bass
        self._mid = 0.12 * target_m + 0.88 * self._mid
        self._high = 0.12 * target_h + 0.88 * self._high

        self._phase += 0.010 + self._energy * 0.018
        self._frame_div = (self._frame_div + 1) & 7
        if (not active) and (self._energy < 0.002) and (abs(vis_diff) < 0.005):
            if self._frame_div != 0:
                return
        elif (self._frame_div & 1) != 0:
            return
        self._render_glow_buffer()
        self._update_ambient_only()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setClipRegion(event.region())
        if self._glass_mode:
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        p.drawImage(self.rect(), self._glow_img)

        # Chỉ vẽ 4 dấu định vị góc mảnh + viền kính mờ siêu nhẹ (không blit pixmap toàn màn hình)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        w, h = self.width(), self.height()
        if self._glass_mode:
            p.setPen(QPen(QColor(255, 255, 255, 72), 1.0))
            p.drawLine(10, 0, w - 10, 0)

        p.setPen(QPen(QColor(14, 110, 125, 58), 1.0))
        m, arm = 7, 9
        p.drawLine(m, m, m + arm, m)
        p.drawLine(m, m, m, m + arm)
        p.drawLine(w - m, m, w - m - arm, m)
        p.drawLine(w - m, m, w - m, m + arm)
        p.drawLine(m, h - m, m + arm, h - m)
        p.drawLine(m, h - m, m, h - m - arm)
        p.drawLine(w - m, h - m, w - m - arm, h - m)
        p.drawLine(w - m, h - m, w - m, h - m - arm)

        p.end()
