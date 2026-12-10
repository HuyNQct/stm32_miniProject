from PyQt6.QtCore import (
    Qt, QRectF, QPointF, QVariantAnimation, QEasingCurve, pyqtSignal, QSize
)
from PyQt6.QtGui import (
    QPainter, QColor, QLinearGradient, QRadialGradient, QPen, QBrush,
    QPainterPath, QFontMetrics, QPixmap
)
from PyQt6.QtWidgets import QPushButton, QWidget, QStackedWidget


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _lerp_color(c1: QColor, c2: QColor, t: float) -> QColor:
    t = max(0.0, min(1.0, t))
    return QColor(
        int(_lerp(c1.red(), c2.red(), t)),
        int(_lerp(c1.green(), c2.green(), t)),
        int(_lerp(c1.blue(), c2.blue(), t)),
        int(_lerp(c1.alpha(), c2.alpha(), t)),
    )


class LiquidGlassButton(QPushButton):
    """Nút bấm phong cách macOS 27 Liquid Glass: kính mờ dịu mắt, ánh phản xạ theo con trỏ và chuyển tiếp mượt."""

    def __init__(self, text: str = "", variant: str = "default", parent=None):
        super().__init__(text, parent)
        self._variant = variant
        self._active = False
        self._hover_t = 0.0
        self._press_t = 0.0
        self._active_t = 0.0
        self._cursor_pos = QPointF(-1.0, -1.0)
        self._hovered = False

        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        if variant == "compact":
            self.setFixedHeight(26)
        else:
            self.setMinimumHeight(32)

        self._hover_anim = QVariantAnimation(self)
        self._hover_anim.setDuration(170)
        self._hover_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._hover_anim.valueChanged.connect(self._on_hover_val)

        self._press_anim = QVariantAnimation(self)
        self._press_anim.setDuration(95)
        self._press_anim.setEasingCurve(QEasingCurve.Type.OutQuad)
        self._press_anim.valueChanged.connect(self._on_press_val)

        self._active_anim = QVariantAnimation(self)
        self._active_anim.setDuration(220)
        self._active_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._active_anim.valueChanged.connect(self._on_active_val)

    def _on_hover_val(self, val) -> None:
        self._hover_t = float(val)
        self.update()

    def _on_press_val(self, val) -> None:
        self._press_t = float(val)
        self.update()

    def _on_active_val(self, val) -> None:
        self._active_t = float(val)
        self.update()

    def set_variant(self, variant: str) -> None:
        if self._variant != variant:
            self._variant = variant
            self.update()

    def set_active(self, active: bool, animate: bool = True) -> None:
        active = bool(active)
        if self._active == active:
            return
        self._active = active
        super().setProperty("active", active)
        target = 1.0 if active else 0.0
        if animate and self.isVisible():
            self._active_anim.stop()
            self._active_anim.setStartValue(self._active_t)
            self._active_anim.setEndValue(target)
            self._active_anim.start()
        else:
            self._active_anim.stop()
            self._active_t = target
            self.update()

    def setProperty(self, name: str, value) -> bool:
        if name == "active":
            self.set_active(bool(value), animate=True)
            return True
        return super().setProperty(name, value)

    def sizeHint(self) -> QSize:
        fm = QFontMetrics(self.font())
        tw = fm.horizontalAdvance(self.text())
        if self._variant == "compact":
            return QSize(max(52, tw + 22), 26)
        return QSize(max(68, tw + 26), 32)

    def minimumSizeHint(self) -> QSize:
        fm = QFontMetrics(self.font())
        tw = fm.horizontalAdvance(self.text())
        if self._variant == "compact":
            return QSize(max(44, tw + 18), 26)
        return QSize(max(48, tw + 18), 32)

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        if not self.isEnabled():
            return
        self._hovered = True
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_t)
        self._hover_anim.setEndValue(1.0)
        self._hover_anim.start()

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        self._hovered = False
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_t)
        self._hover_anim.setEndValue(0.0)
        self._hover_anim.start()

    def mouseMoveEvent(self, event) -> None:
        super().mouseMoveEvent(event)
        if self.isEnabled():
            self._cursor_pos = event.position()
            self.update()

    def mousePressEvent(self, event) -> None:
        super().mousePressEvent(event)
        if self.isEnabled() and event.button() == Qt.MouseButton.LeftButton:
            self._cursor_pos = event.position()
            self._press_anim.stop()
            self._press_anim.setStartValue(self._press_t)
            self._press_anim.setEndValue(1.0)
            self._press_anim.start()

    def mouseReleaseEvent(self, event) -> None:
        super().mouseReleaseEvent(event)
        self._press_anim.stop()
        self._press_anim.setStartValue(self._press_t)
        self._press_anim.setEndValue(0.0)
        self._press_anim.start()

    def paintEvent(self, event) -> None:
        del event
        w = float(self.width())
        h = float(self.height())
        if w <= 2.0 or h <= 2.0:
            return

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        enabled = self.isEnabled()
        ht = self._hover_t if enabled else 0.0
        pt = self._press_t if enabled else 0.0
        at = self._active_t

        # Nhấn chìm nhẹ 0.7 px tạo cảm giác bấm vật lý
        inset = 0.6 + 0.35 * pt
        rect = QRectF(inset, inset + 0.4 * pt, w - 2.0 * inset, h - 2.0 * inset - 0.4 * pt)
        radius = 7.5 if self._variant == "compact" else 9.0

        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)

        if not enabled:
            top_c = QColor(225, 232, 239, 138)
            bot_c = QColor(214, 223, 232, 132)
            rim_top = QColor(255, 255, 255, 85)
            rim_bot = QColor(168, 182, 196, 110)
            text_c = QColor(118, 133, 148, 220)
        elif self._variant == "primary":
            top_c = _lerp_color(QColor(22, 128, 146, 222), QColor(14, 108, 124, 238), ht * 0.7 + pt * 0.3)
            bot_c = _lerp_color(QColor(12, 102, 118, 232), QColor(9, 86, 100, 245), ht * 0.7 + pt * 0.3)
            rim_top = QColor(175, 232, 242, int(135 + 45 * ht))
            rim_bot = QColor(8, 74, 88, 190)
            text_c = QColor(242, 247, 250, 255)
        elif self._variant == "danger":
            top_c = _lerp_color(QColor(238, 214, 216, 182), QColor(232, 196, 200, 208), ht * 0.7 + pt * 0.3)
            bot_c = _lerp_color(QColor(228, 198, 202, 172), QColor(222, 182, 188, 204), ht * 0.7 + pt * 0.3)
            rim_top = QColor(255, 244, 245, int(145 + 40 * ht))
            rim_bot = QColor(198, 144, 148, int(165 + 40 * ht))
            text_c = QColor(152, 34, 38, 255)
        else:
            # Kính mờ sương lạnh (không trắng chói, chuyển mượt sang tint ngọc lam khi active)
            base_top = _lerp_color(QColor(234, 240, 246, 168), QColor(210, 232, 238, 202), at)
            base_bot = _lerp_color(QColor(218, 227, 236, 152), QColor(192, 222, 230, 192), at)
            hov_top = _lerp_color(QColor(241, 246, 250, 196), QColor(200, 228, 236, 218), at)
            hov_bot = _lerp_color(QColor(224, 234, 243, 182), QColor(182, 216, 226, 208), at)
            top_c = _lerp_color(base_top, hov_top, ht)
            bot_c = _lerp_color(base_bot, hov_bot, ht)
            if pt > 0.01:
                top_c = _lerp_color(top_c, QColor(196, 214, 228, 205), pt * 0.6)
                bot_c = _lerp_color(bot_c, QColor(188, 208, 224, 205), pt * 0.6)

            rim_top = _lerp_color(
                QColor(255, 255, 255, int(145 + 50 * ht)),
                QColor(218, 245, 250, int(175 + 45 * ht)),
                at,
            )
            rim_bot = _lerp_color(
                QColor(156, 174, 192, int(145 + 35 * ht)),
                QColor(16, 118, 134, int(175 + 45 * ht)),
                at,
            )
            text_c = _lerp_color(QColor(27, 36, 44, 255), QColor(10, 92, 106, 255), at)

        # Lớp kính chính (vertical frost depth)
        bg_grad = QLinearGradient(rect.left(), rect.top(), rect.left(), rect.bottom())
        bg_grad.setColorAt(0.0, top_c)
        bg_grad.setColorAt(0.45, _lerp_color(top_c, bot_c, 0.42))
        bg_grad.setColorAt(1.0, bot_c)
        p.fillPath(path, QBrush(bg_grad))

        # Ánh khúc xạ Liquid Glass di chuyển mượt theo con trỏ chuột khi hover
        if enabled and ht > 0.02 and self._cursor_pos.x() >= 0.0:
            p.save()
            p.setClipPath(path)
            rad = max(w * 0.55, 42.0)
            sheen = QRadialGradient(self._cursor_pos, rad)
            if self._variant == "primary":
                sheen.setColorAt(0.0, QColor(175, 236, 246, int(58 * ht)))
                sheen.setColorAt(1.0, QColor(175, 236, 246, 0))
            else:
                sheen.setColorAt(0.0, QColor(255, 255, 255, int(74 * ht)))
                sheen.setColorAt(0.55, QColor(235, 246, 255, int(24 * ht)))
                sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.fillRect(rect, QBrush(sheen))
            p.restore()

        # Viền khúc xạ (sáng nhẹ mép trên, dịu sâu mép dưới)
        rim_grad = QLinearGradient(rect.left(), rect.top(), rect.left(), rect.bottom())
        rim_grad.setColorAt(0.0, rim_top)
        rim_grad.setColorAt(0.35, _lerp_color(rim_top, rim_bot, 0.52))
        rim_grad.setColorAt(1.0, rim_bot)
        p.setPen(QPen(QBrush(rim_grad), 1.05))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)

        # Dải phản sáng nội kính mảnh phía trên (đặc trưng Liquid Glass, không chói)
        inner_top = QRectF(rect.left() + radius * 0.5, rect.top() + 1.0, rect.width() - radius, 1.0)
        if inner_top.width() > 6.0:
            spec_alpha = int((65 + 40 * ht) if self._variant != "primary" else (55 + 35 * ht))
            p.setPen(QPen(QColor(255, 255, 255, spec_alpha if enabled else 30), 1.0))
            p.drawLine(
                QPointF(inner_top.left(), inner_top.top()),
                QPointF(inner_top.right(), inner_top.top()),
            )

        # Nhãn chữ sắc nét
        font = self.font()
        font.setPixelSize(12 if self._variant == "compact" else 13)
        font.setWeight(600 if (self._variant == "primary" or at > 0.5) else 500)
        p.setFont(font)
        p.setPen(text_c)
        text_rect = rect.adjusted(4.0, 0.0, -4.0, 0.0)
        p.drawText(text_rect, Qt.AlignmentFlag.AlignCenter, self.text())

        p.end()


class LiquidSegmentedControl(QWidget):
    """Thanh tab kiểu macOS 27 Liquid Glass với viên thuốc kính trượt mượt giữa các tab."""

    currentChanged = pyqtSignal(int)

    def __init__(self, items: list[tuple[str, int]], parent=None):
        super().__init__(parent)
        self._labels = [label for label, _ in items]
        self._weights = [float(w) for _, w in items]
        self._total_w = max(1.0, sum(self._weights))
        self._index = 0
        self._hover_idx = -1

        self._pill_x = 0.0
        self._pill_w = 0.0
        self._pill_ready = False
        self._hover_alpha = 0.0

        self.setFixedHeight(36)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._slide_anim = QVariantAnimation(self)
        self._slide_anim.setDuration(240)
        self._slide_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._slide_anim.valueChanged.connect(self._on_slide_step)
        self._slide_start_x = 0.0
        self._slide_start_w = 0.0
        self._slide_end_x = 0.0
        self._slide_end_w = 0.0

        self._hover_anim = QVariantAnimation(self)
        self._hover_anim.setDuration(150)
        self._hover_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._hover_anim.valueChanged.connect(self._on_hover_step)

    def _on_slide_step(self, val) -> None:
        t = float(val)
        self._pill_x = _lerp(self._slide_start_x, self._slide_end_x, t)
        self._pill_w = _lerp(self._slide_start_w, self._slide_end_w, t)
        self.update()

    def _on_hover_step(self, val) -> None:
        self._hover_alpha = float(val)
        self.update()

    def tab_rects(self) -> list[QRectF]:
        pad = 3.5
        gap = 2.0
        n = len(self._labels)
        avail_w = max(10.0, float(self.width()) - 2.0 * pad - gap * (n - 1))
        h = float(self.height()) - 2.0 * pad
        rects: list[QRectF] = []
        x = pad
        for w_weight in self._weights:
            rw = avail_w * (w_weight / self._total_w)
            rects.append(QRectF(x, pad, rw, h))
            x += rw + gap
        return rects

    def labels(self) -> list[str]:
        return list(self._labels)

    def currentIndex(self) -> int:
        return self._index

    def setCurrentIndex(self, index: int, animate: bool = True) -> None:
        if not (0 <= index < len(self._labels)):
            return
        changed = (index != self._index)
        self._index = index
        rects = self.tab_rects()
        target = rects[index]

        if animate and self._pill_ready and self.isVisible():
            self._slide_anim.stop()
            self._slide_start_x = self._pill_x
            self._slide_start_w = self._pill_w
            self._slide_end_x = target.x()
            self._slide_end_w = target.width()
            self._slide_anim.setStartValue(0.0)
            self._slide_anim.setEndValue(1.0)
            self._slide_anim.start()
        else:
            self._slide_anim.stop()
            self._pill_x = target.x()
            self._pill_w = target.width()
            self._pill_ready = True
            self.update()

        if changed:
            self.currentChanged.emit(index)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        rects = self.tab_rects()
        if rects:
            r = rects[self._index]
            self._pill_x = r.x()
            self._pill_w = r.width()
            self._pill_ready = True

    def mouseMoveEvent(self, event) -> None:
        pos = event.position()
        rects = self.tab_rects()
        found = -1
        for i, r in enumerate(rects):
            if r.contains(pos):
                found = i
                break
        if found != self._hover_idx:
            self._hover_idx = found
            self._hover_anim.stop()
            self._hover_anim.setStartValue(self._hover_alpha)
            self._hover_anim.setEndValue(1.0 if found >= 0 and found != self._index else 0.0)
            self._hover_anim.start()

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        self._hover_idx = -1
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_alpha)
        self._hover_anim.setEndValue(0.0)
        self._hover_anim.start()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position()
            for i, r in enumerate(self.tab_rects()):
                if r.contains(pos):
                    self.setCurrentIndex(i, animate=True)
                    break

    def paintEvent(self, event) -> None:
        del event
        w = float(self.width())
        h = float(self.height())
        if w <= 4.0 or h <= 4.0:
            return

        rects = self.tab_rects()
        if not self._pill_ready and rects:
            self._pill_x = rects[self._index].x()
            self._pill_w = rects[self._index].width()
            self._pill_ready = True

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # Khay kính lõm mờ (recessed frosted glass track)
        track = QRectF(0.5, 0.5, w - 1.0, h - 1.0)
        track_path = QPainterPath()
        track_path.addRoundedRect(track, 11.0, 11.0)
        t_grad = QLinearGradient(0.0, 0.0, 0.0, h)
        t_grad.setColorAt(0.0, QColor(194, 208, 222, 148))
        t_grad.setColorAt(1.0, QColor(214, 226, 238, 136))
        p.fillPath(track_path, QBrush(t_grad))

        t_rim = QLinearGradient(0.0, 0.0, 0.0, h)
        t_rim.setColorAt(0.0, QColor(148, 166, 184, 155))
        t_rim.setColorAt(1.0, QColor(255, 255, 255, 140))
        p.setPen(QPen(QBrush(t_rim), 1.0))
        p.drawPath(track_path)

        # Vệt sáng nhẹ khi di chuột qua tab chưa chọn
        if 0 <= self._hover_idx < len(rects) and self._hover_idx != self._index and self._hover_alpha > 0.02:
            hr = rects[self._hover_idx]
            hp = QPainterPath()
            hp.addRoundedRect(hr, 8.0, 8.0)
            p.fillPath(hp, QBrush(QColor(242, 247, 252, int(86 * self._hover_alpha))))

        # Viên thuốc kính Liquid Glass trượt mượt
        pill = QRectF(self._pill_x, 3.5, self._pill_w, h - 7.0)
        pill_path = QPainterPath()
        pill_path.addRoundedRect(pill, 8.0, 8.0)

        p_grad = QLinearGradient(pill.left(), pill.top(), pill.left(), pill.bottom())
        p_grad.setColorAt(0.0, QColor(244, 248, 252, 218))
        p_grad.setColorAt(0.55, QColor(232, 240, 247, 204))
        p_grad.setColorAt(1.0, QColor(222, 234, 244, 196))
        p.fillPath(pill_path, QBrush(p_grad))

        p_rim = QLinearGradient(pill.left(), pill.top(), pill.left(), pill.bottom())
        p_rim.setColorAt(0.0, QColor(255, 255, 255, 215))
        p_rim.setColorAt(0.45, QColor(186, 208, 224, 160))
        p_rim.setColorAt(1.0, QColor(142, 168, 190, 175))
        p.setPen(QPen(QBrush(p_rim), 1.05))
        p.drawPath(pill_path)

        # Vẽ nhãn chữ cả 4 tab
        font = self.font()
        font.setPixelSize(12)
        for i, (label, r) in enumerate(zip(self._labels, rects)):
            is_sel = (i == self._index)
            font.setWeight(600 if is_sel else 500)
            p.setFont(font)
            if is_sel:
                p.setPen(QColor(10, 102, 118, 255))
            elif i == self._hover_idx:
                p.setPen(QColor(27, 36, 44, 235))
            else:
                p.setPen(QColor(68, 84, 98, 235))
            p.drawText(r, Qt.AlignmentFlag.AlignCenter, label)

        p.end()


class _SlideOverlay(QWidget):
    """Lớp phủ tạm vẽ chuyển tiếp trượt + hòa tan mượt trong 210 ms khi đổi tab."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self._old_pm: QPixmap | None = None
        self._new_pm: QPixmap | None = None
        self._progress = 1.0
        self._direction = 1
        self.hide()

    def start_transition(self, old_pm: QPixmap, new_pm: QPixmap, direction: int) -> None:
        self._old_pm = old_pm
        self._new_pm = new_pm
        self._direction = 1 if direction >= 0 else -1
        self._progress = 0.0
        self.setGeometry(self.parentWidget().rect())
        self.raise_()
        self.show()

    def set_progress(self, t: float) -> None:
        self._progress = max(0.0, min(1.0, t))
        self.update()

    def clear_transition(self) -> None:
        self._old_pm = None
        self._new_pm = None
        self.hide()

    def paintEvent(self, event) -> None:
        del event
        if self._old_pm is None or self._new_pm is None:
            return
        p = QPainter(self)
        t = self._progress
        travel = 16.0 * self._direction

        # Trang cũ trượt nhẹ ra và mờ dần
        p.setOpacity(max(0.0, 1.0 - t * 1.15))
        p.drawPixmap(int(-travel * t), 0, self._old_pm)

        # Trang mới trượt nhẹ vào và hiện dần
        p.setOpacity(min(1.0, t * 1.1))
        p.drawPixmap(int(travel * (1.0 - t)), 0, self._new_pm)
        p.end()


class SmoothStackedWidget(QStackedWidget):
    """QStackedWidget có chuyển tiếp trượt + fade mượt mà kiểu macOS (0 tốn CPU khi đứng yên)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._overlay = _SlideOverlay(self)
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(210)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim_val)
        self._anim.finished.connect(self._on_anim_done)

    def _on_anim_val(self, val) -> None:
        self._overlay.set_progress(float(val))

    def _on_anim_done(self) -> None:
        self._overlay.clear_transition()

    def setCurrentIndex(self, index: int) -> None:
        old_idx = self.currentIndex()
        if index == old_idx or not (0 <= index < self.count()):
            return
        if not self.isVisible() or old_idx < 0 or self.width() < 20 or self.height() < 20:
            self._anim.stop()
            self._overlay.clear_transition()
            super().setCurrentIndex(index)
            return

        self._anim.stop()
        self._overlay.clear_transition()

        old_w = self.widget(old_idx)
        new_w = self.widget(index)
        old_pm = old_w.grab()

        super().setCurrentIndex(index)
        new_w.resize(self.size())
        new_pm = new_w.grab()

        direction = 1 if index > old_idx else -1
        self._overlay.start_transition(old_pm, new_pm, direction)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.start()
