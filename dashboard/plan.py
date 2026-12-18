from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtWidgets import QWidget
from PySide6.QtGui import QPainter, QColor, QPen, QFont


class Plan(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(340, 245)
        self.plan = None
        self.index = 0

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#101b27"))
        p.setPen(QColor("#263542"))
        for x in range(12, self.width(), 20):
            for y in range(12, self.height(), 20):
                p.drawPoint(x, y)
        center = Qt.AlignCenter
        if not self.plan:
            p.setPen(QColor("#c6dbe5"))
            p.setFont(QFont("Segoe UI", 13))
            p.drawText(
                self.rect(),
                center,
                "Start with a plot and a room list\n\nEdit brief    /    Load training site",
            )
            p.end()
            return
        b = self.plan["brief"]
        level = self.plan["levels"][self.index]
        factor = 1 / 0.3048 if b["display"] == "ft" else 1
        k = min((self.width() - 64) / b["width"], (self.height() - 60) / b["depth"])
        ox = (self.width() - b["width"] * k) / 2
        oy = (self.height() + b["depth"] * k) / 2 - 4

        def pos(x, y):
            return QPointF(ox + (x + b["left"]) * k, oy - (y + b["front"]) * k)

        p.setPen(QPen(QColor("#8da7b9"), 1, Qt.DashLine))
        p.drawRect(QRectF(ox, oy - b["depth"] * k, k * b["width"], k * b["depth"]))
        p.setPen(QColor("#acc0cd"))
        p.drawText(QRectF(0, oy + 4, self.width(), 22), center, "ROAD    /    " + b["road"][:26])
        p.drawText(
            QRectF(0, 0, self.width(), 22),
            center,
            f'{b["width"]*factor:.2f} × {b["depth"]*factor:.2f} ' + b["display"],
        )
        for r in level["rooms"]:
            x, y, w, d = (r[q] for q in ("x", "y", "w", "d"))
            rect = QRectF(pos(x, y + d), pos(x + w, y))
            color = {
                "Stair": "#344052",
                "Hall": "#253746",
                "Balcony": "#325247",
                "Parking": "#354552",
            }.get(r["name"], "#224b52" if r["name"].startswith("Bed") else "#244057")
            p.fillRect(rect, QColor(color))
            p.setPen(QColor("#effafa"))
            p.save()
            p.translate(rect.center())
            if rect.width() < rect.height() * 0.5:
                p.rotate(-90)
            font = QFont("Segoe UI")
            font.setPixelSize(
                max(
                    7,
                    min(
                        14,
                        int(max(rect.width(), rect.height()) / 8),
                        int(min(rect.width(), rect.height()) / 3),
                    ),
                )
            )
            p.setFont(font)
            lines = r["name"]
            if min(rect.width(), rect.height()) > 30:
                lines += f"\n{w*factor:.1f} × {d*factor:.1f}"
            p.drawText(QRectF(-110, -35, 220, 70), center, lines)
            p.restore()
        p.setPen(QPen(QColor("#cadfe9"), 2))
        for x, y, u, v in level["walls"]:
            p.drawLine(pos(x, y), pos(u, v))
        p.setPen(QPen(QColor("#5de1ca"), 3))
        for o in level["openings"]:
            if o["kind"] == "Window":
                p.drawLine(pos(o["x"], o["y"]), pos(o["x"], o["y"] + o["size"]))
        p.end()
