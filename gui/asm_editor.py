import sys, tempfile, traceback
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton,
    QFileDialog, QMessageBox, QPlainTextEdit, QWidget, QTextEdit
)
from PyQt5.QtGui import QColor, QPainter, QTextFormat, QTextCharFormat
from PyQt5.QtCore import Qt, QRect, QSize

from assembler import parser, encoder
from assembler.parser import AsmSyntaxError

class LineNumberArea(QWidget):
    def __init__(self, editor):
        super().__init__(editor)
        self.code_editor = editor

    def sizeHint(self):
        return QSize(self.code_editor.line_number_area_width(), 0)

    def paintEvent(self, event):
        self.code_editor.line_number_area_paint_event(event)


class LineNumberedEditor(QPlainTextEdit):
    def __init__(self):
        super().__init__()
        self.line_number_area = LineNumberArea(self)
        self.blockCountChanged.connect(self.update_line_number_area_width)
        self.updateRequest.connect(self.update_line_number_area)
        self.cursorPositionChanged.connect(self.highlight_current_line)
        self.update_line_number_area_width(0)
        self.highlight_current_line()

    def line_number_area_width(self):
        digits = len(str(max(1, self.blockCount())))
        return 12 + self.fontMetrics().width('9') * digits

    def update_line_number_area_width(self, _):
        self.setViewportMargins(self.line_number_area_width(), 0, 0, 0)

    def update_line_number_area(self, rect, dy):
        if dy:
            self.line_number_area.scroll(0, dy)
        else:
            self.line_number_area.update(0, rect.y(), self.line_number_area.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self.update_line_number_area_width(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        cr = self.contentsRect()
        self.line_number_area.setGeometry(QRect(cr.left(), cr.top(),
                                                self.line_number_area_width(), cr.height()))

    def line_number_area_paint_event(self, event):
        painter = QPainter(self.line_number_area)
        painter.fillRect(event.rect(), QColor("#F76199"))

        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        top = int(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
        bottom = top + int(self.blockBoundingRect(block).height())

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                number = str(block_number + 1)
                painter.setPen(Qt.white)
                painter.drawText(0, top, self.line_number_area.width() - 4,
                                 self.fontMetrics().height(),
                                 Qt.AlignRight, number)
            block = block.next()
            top = bottom
            bottom = top + int(self.blockBoundingRect(block).height())
            block_number += 1

    def highlight_current_line(self):
        extra_selections = []
        if not self.isReadOnly():
            line_color = QColor(247, 97, 153, 80) # F0849E
            sel = QTextEdit.ExtraSelection()
            sel.format.setBackground(line_color)
            sel.format.setProperty(QTextFormat.FullWidthSelection, True)
            sel.cursor = self.textCursor()
            sel.cursor.clearSelection()
            extra_selections.append(sel)
        self.setExtraSelections(extra_selections)

    def currentLineFormat(self):
        """Return a QTextCharFormat with background color for current line."""
        fmt = QTextCharFormat()
        fmt.setBackground(QColor(235, 235, 255))
        return fmt

    def highlight_error_line(self, line_number):
        """Underline and tint the given line in red to mark an error."""
        extra = []

        block = self.document().findBlockByNumber(line_number - 1)
        if not block.isValid():
            return

        cursor = self.textCursor()
        cursor.setPosition(block.position())
        cursor.movePosition(cursor.EndOfBlock, cursor.KeepAnchor)  # <-- span the line!

        sel = QTextEdit.ExtraSelection()
        sel.cursor = cursor
        fmt = sel.format
        fmt.setUnderlineStyle(QTextCharFormat.WaveUnderline)
        fmt.setUnderlineColor(QColor(255, 0, 0))  # red underline
        fmt.setBackground(QColor(255, 0, 0, 40))  # faint red tint
        sel.format = fmt

        extra.append(sel)
        self.setExtraSelections(extra)

        self.centerCursor()


class AsmEditorDialog(QDialog):
    def __init__(self, cpu):
        super().__init__()
        self.cpu = cpu
        self.setWindowTitle("Program Editor")
        self.resize(700, 500)

        layout = QVBoxLayout(self)
        self.editor = LineNumberedEditor()
        layout.addWidget(self.editor)

        btn_layout = QHBoxLayout()
        self.load_btn = QPushButton("Load Program (.asm)")
        self.run_btn = QPushButton("Run Program")
        btn_layout.addWidget(self.load_btn)
        btn_layout.addWidget(self.run_btn)
        layout.addLayout(btn_layout)

        self.load_btn.clicked.connect(self.load_program)
        self.run_btn.clicked.connect(self.run_program)

    def load_program(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open ASM Program", "", "ASM files (*.asm)")
        if not path:
            return
        with open(path, "r") as f:
            self.editor.setPlainText(f.read())

    def run_program(self):
        import tempfile
        from PyQt5.QtWidgets import QMessageBox
        import traceback

        asm_text = self.editor.toPlainText()
        if not asm_text.strip():
            QMessageBox.warning(self, "Empty", "Editor is empty.")
            return

        tmp_asm = tempfile.NamedTemporaryFile(delete=False, suffix=".asm", mode="w")
        tmp_asm.write(asm_text)
        tmp_asm.close()

        try:
            instructions = parser.parse_asm_file(tmp_asm.name)
            machine_code, labels = encoder.encode_program(instructions)
            tmp_hex = tmp_asm.name.replace(".asm", ".hex")
            encoder.write_hex_file(machine_code, tmp_hex)
            self.cpu.load_program(tmp_hex)

            QMessageBox.information(
                self, "Program Loaded",
                f"Loaded {len(machine_code)} instructions into memory."
            )

        except AsmSyntaxError as e:
            self.editor.highlight_error_line(e.line)
            QMessageBox.critical(self, "Assembler Error", str(e))

        except Exception as e:
            tb = traceback.format_exc()
            QMessageBox.critical(self, "Unexpected Error", f"{str(e)}\n\n{tb}")
