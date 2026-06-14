"""Schematic background rendered from the Figma-exported SVG."""

import os

from PyQt5.QtGui import QPainter
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtWidgets import QWidget

from gui.schematic_config import SCHEMATIC_HEIGHT, SCHEMATIC_WIDTH


class SchematicWidget(QWidget):
    """Render gui/SmOrSim.svg as the static schematic layer."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(SCHEMATIC_WIDTH, SCHEMATIC_HEIGHT)

        svg_path = os.path.join(os.path.dirname(__file__), "SmOrSim.svg")
        self.renderer = QSvgRenderer(svg_path)
        self._svg_path = svg_path

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        if self.renderer.isValid():
            self.renderer.render(painter)
        else:
            painter.fillRect(self.rect(), "#ffffff")
            painter.drawText(20, 40, f"Schematic SVG not found or invalid: {self._svg_path}")

        painter.end()
