from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPainter, QColor, QFont
from PyQt5.QtWidgets import QWidget


from gui.schematic_config import CENTERED_VALUE_LABELS


class ValueOverlay(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.values = {}   # {label_name: (x, y, text)}
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_TranslucentBackground)

    def set_values(self, values):
        self.values = values
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QColor("#000000"))
        painter.setFont(QFont("Courier New", 12, QFont.Bold))
        # bright green text
        for name, (x, y, text) in self.values.items():
            if name in CENTERED_VALUE_LABELS:
                text_width = painter.fontMetrics().horizontalAdvance(text)
                painter.drawText(x - text_width // 2, y, text)
            else:
                painter.drawText(x, y, text)
