"""Калибровщик: скриншот из боя → тянем рамки областей, пипеткой берём цвета, запоминаем портреты."""
from __future__ import annotations

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen
from PySide6.QtWidgets import (
    QDialog, QFileDialog, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton,
    QVBoxLayout, QWidget,
)

from . import theme as T
from .config import COLOR_NAMES, ROI_LABELS, ROI_NAMES, Config, roi_px
from .detectors import FrameAnalyzer, portrait_hist
from .imgops import bgr_to_hsv


def bgr_to_qimage(img: np.ndarray) -> QImage:
    img = np.ascontiguousarray(img)
    h, w = img.shape[:2]
    return QImage(img.data, w, h, img.strides[0], QImage.Format.Format_BGR888).copy()


def qimage_to_bgr(img: QImage) -> np.ndarray | None:
    if img.isNull():
        return None
    img = img.convertToFormat(QImage.Format.Format_BGR888)
    w, h, stride = img.width(), img.height(), img.bytesPerLine()
    arr = np.frombuffer(img.constBits(), np.uint8, count=stride * h).reshape(h, stride)
    return np.ascontiguousarray(arr[:, : w * 3].reshape(h, w, 3))


class Canvas(QWidget):
    """Скриншот с рамками. ЛКМ-перетаскивание рисует новую рамку для выбранной области,
    в режиме пипетки клик берёт цвет."""

    roi_drawn = Signal(str, list)
    color_picked = Signal(str, int, int)

    def __init__(self, cfg: Config):
        super().__init__()
        self.cfg = cfg
        self.frame: np.ndarray | None = None
        self.qimg: QImage | None = None
        self.selected = ROI_NAMES[0]
        self.picker = False
        self._drag: tuple[QPointF, QPointF] | None = None
        self.setMinimumSize(720, 320)
        self.setMouseTracking(True)
        self._hover: QPointF | None = None

    def set_frame(self, frame: np.ndarray) -> None:
        self.frame = frame
        self.qimg = bgr_to_qimage(frame)
        self.update()

    def _img_rect(self) -> QRectF:
        if not self.qimg:
            return QRectF(self.rect())
        iw, ih = self.qimg.width(), self.qimg.height()
        k = min(self.width() / iw, self.height() / ih)
        w, h = iw * k, ih * k
        return QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h)

    def _to_rel(self, pt: QPointF) -> tuple[float, float]:
        r = self._img_rect()
        return (min(1, max(0, (pt.x() - r.left()) / r.width())),
                min(1, max(0, (pt.y() - r.top()) / r.height())))

    def mousePressEvent(self, e):  # noqa: N802
        if not self.qimg or e.button() != Qt.MouseButton.LeftButton:
            return
        if self.picker:
            x, y = self._to_rel(e.position())
            self.color_picked.emit(self.selected, int(x * (self.qimg.width() - 1)), int(y * (self.qimg.height() - 1)))
            return
        self._drag = (e.position(), e.position())

    def mouseMoveEvent(self, e):  # noqa: N802
        self._hover = e.position()
        if self._drag:
            self._drag = (self._drag[0], e.position())
        self.update()

    def mouseReleaseEvent(self, e):  # noqa: N802
        if not self._drag:
            return
        (x0, y0), (x1, y1) = self._to_rel(self._drag[0]), self._to_rel(self._drag[1])
        self._drag = None
        if abs(x1 - x0) > 0.002 and abs(y1 - y0) > 0.002:
            roi = [round(min(x0, x1), 4), round(min(y0, y1), 4), round(abs(x1 - x0), 4), round(abs(y1 - y0), 4)]
            self.roi_drawn.emit(self.selected, roi)
        self.update()

    def paintEvent(self, e):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), T.BG)
        if not self.qimg:
            p.setPen(T.MUTED)
            p.setFont(T.font(16, "body"))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                       "Сделай скрин из боя (кнопка справа)\nили открой картинку с диска.\n\n"
                       "Лучше всего — бой с боссом в VR-тренировке, чтобы были видны HP и оглушение.")
            return
        r = self._img_rect()
        p.drawImage(r, self.qimg)
        W, H = r.width(), r.height()
        for name, roi in self.cfg.rois.items():
            x, y, w, h = roi
            rr = QRectF(r.left() + x * W, r.top() + y * H, w * W, h * H)
            sel = name == self.selected
            col = T.YELLOW if sel else T.TEAL
            p.setPen(QPen(col, 2.5 if sel else 1.4, Qt.PenStyle.SolidLine if sel else Qt.PenStyle.DashLine))
            p.setBrush(T.with_alpha(col, 0.12 if sel else 0.0))
            p.drawRect(rr)
            p.setFont(T.font(11, "body", QFont.Weight.Bold))
            label = ROI_LABELS[name]
            tw = p.fontMetrics().horizontalAdvance(label) + 10
            p.fillRect(QRectF(rr.left(), rr.top() - 16, tw, 16), T.with_alpha(T.BG, 0.85))
            p.setPen(col)
            p.drawText(QRectF(rr.left() + 5, rr.top() - 16, tw, 16), Qt.AlignmentFlag.AlignVCenter, label)
        if self._drag:
            a, b = self._drag
            p.setPen(QPen(T.YELLOW, 2, Qt.PenStyle.DashLine))
            p.setBrush(T.with_alpha(T.YELLOW, 0.15))
            p.drawRect(QRectF(a, b).normalized())
        if self.picker and self._hover and self.frame is not None:
            x, y = self._to_rel(self._hover)
            px = self.frame[int(y * (self.frame.shape[0] - 1)), int(x * (self.frame.shape[1] - 1))]
            c = QColor(int(px[2]), int(px[1]), int(px[0]))
            p.setPen(QPen(T.WHITE, 2))
            p.setBrush(c)
            p.drawEllipse(self._hover + QPointF(22, -22), 14, 14)


class CalibratorDialog(QDialog):
    def __init__(self, cfg: Config, parent=None, hide_for_capture=None):
        super().__init__(parent)
        self.cfg = cfg
        self.hide_for_capture = hide_for_capture  # окно, которое прячем на время скрина
        self.setWindowTitle("PROXY//COACH — калибровка")
        self.resize(1400, 760)
        self.setStyleSheet(parent.styleSheet() if parent else "")

        self.canvas = Canvas(cfg)
        self.canvas.roi_drawn.connect(self._roi_drawn)
        self.canvas.color_picked.connect(self._color_picked)

        side = QVBoxLayout()
        title = QLabel("КАЛИБРОВКА")
        title.setObjectName("h2")
        side.addWidget(title)
        hint = QLabel("1. Сделай скрин в бою.\n2. Выбери область в списке и обведи её мышью.\n"
                      "3. Для полос включи пипетку и кликни по цвету полосы.\n"
                      "4. Когда на поле стоит персонаж — «Запомнить портрет».")
        hint.setWordWrap(True)
        hint.setObjectName("muted")
        side.addWidget(hint)

        self.list = QListWidget()
        for n in ROI_NAMES:
            it = QListWidgetItem(ROI_LABELS[n])
            it.setData(Qt.ItemDataRole.UserRole, n)
            self.list.addItem(it)
        self.list.setCurrentRow(0)
        self.list.currentItemChanged.connect(self._select)
        side.addWidget(self.list)

        row = QHBoxLayout()
        b_shot = QPushButton("Скрин через 3 с")
        b_shot.clicked.connect(self._delayed_shot)
        b_open = QPushButton("Открыть файл")
        b_open.clicked.connect(self._open)
        row.addWidget(b_shot)
        row.addWidget(b_open)
        side.addLayout(row)

        self.b_pick = QPushButton("Пипетка: выкл")
        self.b_pick.setCheckable(True)
        self.b_pick.toggled.connect(self._toggle_picker)
        side.addWidget(self.b_pick)

        plabel = QLabel("Запомнить портрет активного:")
        plabel.setObjectName("muted")
        side.addWidget(plabel)
        prow = QHBoxLayout()
        for key in ("yixuan", "fufu", "lucia"):
            b = QPushButton(T.CHARACTERS[key]["full"].split()[-1])
            b.clicked.connect(lambda _=False, k=key: self._remember_portrait(k))
            prow.addWidget(b)
        side.addLayout(prow)

        self.readout = QLabel("—")
        self.readout.setObjectName("mono")
        self.readout.setWordWrap(True)
        self.readout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        side.addWidget(self.readout, 1)

        brow = QHBoxLayout()
        b_reset = QPushButton("Сбросить всё")
        b_reset.clicked.connect(self._reset)
        b_save = QPushButton("Сохранить")
        b_save.setObjectName("accent")
        b_save.clicked.connect(self._save)
        brow.addWidget(b_reset)
        brow.addWidget(b_save)
        side.addLayout(brow)

        sidew = QWidget()
        sidew.setLayout(side)
        sidew.setFixedWidth(380)
        lay = QHBoxLayout(self)
        lay.addWidget(self.canvas, 1)
        lay.addWidget(sidew)

    # ---------- действия ----------
    def _select(self, cur, _prev=None):
        if cur:
            self.canvas.selected = cur.data(Qt.ItemDataRole.UserRole)
            self.canvas.update()

    def _toggle_picker(self, on: bool):
        self.canvas.picker = on
        self.b_pick.setText("Пипетка: ВКЛ — кликни по цвету" if on else "Пипетка: выкл")

    def _delayed_shot(self):
        targets = [w for w in (self, self.hide_for_capture) if w]
        for w in targets:
            w.hide()
        QTimer.singleShot(3000, lambda: self._do_shot(targets))

    def _do_shot(self, targets):
        try:
            from .capture import grab_full

            self.canvas.set_frame(grab_full(int(self.cfg["monitor"])))
        finally:
            for w in reversed(targets):
                w.show()
        self._refresh()

    def _open(self):
        path, _ = QFileDialog.getOpenFileName(self, "Скриншот", "", "Картинки (*.png *.jpg *.jpeg *.bmp)")
        if path:
            img = qimage_to_bgr(QImage(path))
            if img is not None:
                self.canvas.set_frame(img)
                self._refresh()

    def _roi_drawn(self, name: str, roi: list):
        self.cfg.rois[name] = roi
        self._refresh()

    def _color_picked(self, name: str, x: int, y: int):
        if name not in COLOR_NAMES or self.canvas.frame is None:
            self.readout.setText(f"Для «{ROI_LABELS[name]}» цвет не нужен. Пипетка работает для: "
                                 + ", ".join(ROI_LABELS[n] for n in COLOR_NAMES))
            return
        f = self.canvas.frame
        patch = f[max(0, y - 2):y + 3, max(0, x - 2):x + 3]
        hsv = bgr_to_hsv(patch).reshape(-1, 3)
        h, s, v = (int(np.median(hsv[:, i])) for i in range(3))
        lo = [(h - 9) % 180, max(40, s - 80), max(60, v - 70)]
        hi = [(h + 9) % 180, 255, 255]
        self.cfg.colors[name] = {"lo": lo, "hi": hi}
        self._refresh(extra=f"цвет для «{ROI_LABELS[name]}»: HSV {h},{s},{v}")

    def _remember_portrait(self, key: str):
        if self.canvas.frame is None:
            return
        f = self.canvas.frame
        x, y, w, h = roi_px(self.cfg.rois["active_portrait"], f.shape[1], f.shape[0])
        self.cfg.data.setdefault("portraits", {})[key] = portrait_hist(f[y:y + h, x:x + w])
        self._refresh(extra=f"портрет запомнен: {T.CHARACTERS[key]['full']}")

    def _refresh(self, extra: str = ""):
        self.canvas.update()
        if self.canvas.frame is None:
            return
        obs = FrameAnalyzer(self.cfg).analyze(self.canvas.frame, 0.0)
        known = ", ".join(T.CHARACTERS[k]["full"] for k in (self.cfg.data.get("portraits") or {})) or "нет"
        lines = [
            f"бой (твоя HP):   {'да' if obs.in_combat_raw else 'нет'}  [полоса {obs.team_hp * 100:.0f}%]",
            f"босс сверху:     {'да' if obs.boss_hp >= self.cfg.th['boss_hp_fill'] else 'нет'}  [{obs.boss_hp * 100:.0f}%]",
            f"оглушение:       {obs.daze * 100:.0f}%" if obs.daze is not None else "оглушение:       —",
            f"жёлтый в зоне:   {obs.flash_ratio:.3f}",
            f"ульта:           {obs.ult_score:.2f}  {'ГОТОВА' if obs.ult_ready else ''}",
            f"активный:        {obs.active or '?'}  [{obs.active_score:.2f}]",
            f"портреты:        {known}",
        ]
        if extra:
            lines += ["", extra]
        self.readout.setText("\n".join(lines))

    def _reset(self):
        self.cfg.reset()
        self.canvas.cfg = self.cfg
        self._refresh(extra="настройки сброшены к стартовым")

    def _save(self):
        self.cfg.save()
        self._refresh(extra=f"сохранено → {self.cfg.user_path}")
