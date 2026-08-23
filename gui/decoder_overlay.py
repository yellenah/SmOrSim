"""Dynamic decoder label overlay that renders ISA instruction names on the schematic."""

from PyQt5.QtWidgets import QWidget
from PyQt5.QtGui import QPainter, QColor, QFont, QPen
from PyQt5.QtCore import Qt, QRect

from isa import MNEMONICS
from gui.schematic_config import (
    DECODER_LABEL_X,
    DECODER_LABEL_Y_START,
    DECODER_LABEL_SPACING,
    DECODER_LABEL_WIDTH,
    DECODER_LABEL_HEIGHT,
)


class DecoderOverlay(QWidget):
    """Draws instruction mnemonic labels next to the decoder output lines."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._active_mnem = None

    def set_active(self, mnemonic: str = None):
        """Highlight the active decoder output."""
        self._active_mnem = mnemonic
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        n = len(MNEMONICS)
        bg_rect = QRect(
            DECODER_LABEL_X - 1,
            DECODER_LABEL_Y_START - 2,
            DECODER_LABEL_WIDTH + 2,
            n * DECODER_LABEL_SPACING + 4,
        )
        painter.fillRect(bg_rect, QColor("white"))

        font = QFont()
        font.setStyleHint(QFont.SansSerif)
        font.setFamily("Helvetica Neue")
        font.setPointSize(10)
        painter.setFont(font)

        for i, mnem in enumerate(MNEMONICS):
            y = DECODER_LABEL_Y_START + i * DECODER_LABEL_SPACING

            if mnem == self._active_mnem:
                painter.setPen(QPen(QColor("#00D000"), 1))
                font.setBold(True)
                painter.setFont(font)
            else:
                painter.setPen(QPen(QColor("black"), 1))
                font.setBold(False)
                painter.setFont(font)

            rect = QRect(DECODER_LABEL_X, y, DECODER_LABEL_WIDTH, DECODER_LABEL_HEIGHT)
            painter.drawText(rect, Qt.AlignLeft | Qt.AlignVCenter, mnem)

        painter.end()
