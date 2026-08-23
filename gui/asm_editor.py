import os
import tempfile
import traceback

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton,
    QFileDialog, QMessageBox, QPlainTextEdit, QWidget, QTextEdit,
)
from PyQt5.QtGui import QColor, QPainter, QTextFormat, QTextCharFormat
from PyQt5.QtCore import Qt, QRect, QSize

from assembler import parser, encoder
from assembler.errors import AssemblerError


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
        return 12 + self.fontMetrics().width("9") * digits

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
        self.line_number_area.setGeometry(
            QRect(cr.left(), cr.top(), self.line_number_area_width(), cr.height())
        )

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
                painter.drawText(
                    0, top, self.line_number_area.width() - 4,
                    self.fontMetrics().height(), Qt.AlignRight, number,
                )
            block = block.next()
            top = bottom
            bottom = top + int(self.blockBoundingRect(block).height())
            block_number += 1

    def highlight_current_line(self):
        extra_selections = []
        if not self.isReadOnly():
            sel = QTextEdit.ExtraSelection()
            sel.format.setBackground(QColor(247, 97, 153, 80))
            sel.format.setProperty(QTextFormat.FullWidthSelection, True)
            sel.cursor = self.textCursor()
            sel.cursor.clearSelection()
            extra_selections.append(sel)
        self.setExtraSelections(extra_selections)

    def highlight_error_line(self, line_number):
        block = self.document().findBlockByNumber(line_number - 1)
        if not block.isValid():
            return

        cursor = self.textCursor()
        cursor.setPosition(block.position())
        cursor.movePosition(cursor.EndOfBlock, cursor.KeepAnchor)

        sel = QTextEdit.ExtraSelection()
        sel.cursor = cursor
        fmt = sel.format
        fmt.setUnderlineStyle(QTextCharFormat.WaveUnderline)
        fmt.setUnderlineColor(QColor(255, 0, 0))
        fmt.setBackground(QColor(255, 0, 0, 40))
        sel.format = fmt

        self.setExtraSelections([sel])
        self.centerCursor()


class AsmEditorDialog(QDialog):
    def __init__(self, cpu):
        super().__init__()
        self.cpu = cpu
        self.hex_path = None
        self.last_error = None
        self._current_file_path = None
        self.setWindowTitle("Program Editor")
        self.resize(700, 500)

        layout = QVBoxLayout(self)
        self.editor = LineNumberedEditor()
        layout.addWidget(self.editor)

        btn_layout = QHBoxLayout()
        self.load_btn = QPushButton("Load Program (.asm)")
        self.save_btn = QPushButton("Save")
        self.save_as_btn = QPushButton("Save As...")
        self.assemble_btn = QPushButton("Assemble && Load")
        btn_layout.addWidget(self.load_btn)
        btn_layout.addWidget(self.save_btn)
        btn_layout.addWidget(self.save_as_btn)
        btn_layout.addWidget(self.assemble_btn)
        layout.addLayout(btn_layout)

        self.load_btn.clicked.connect(self.load_program)
        self.save_btn.clicked.connect(self.save_file)
        self.save_as_btn.clicked.connect(self.save_file_as)
        self.assemble_btn.clicked.connect(self.assemble_program)

    def load_program(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open ASM Program", "", "ASM files (*.asm)")
        if not path:
            return
        with open(path, "r") as f:
            self.editor.setPlainText(f.read())
        self._current_file_path = path
        self._update_title()

    def save_file(self):
        """Save to current file path, or prompt Save As if none set."""
        if self._current_file_path:
            self._write_file(self._current_file_path)
        else:
            self.save_file_as()

    def save_file_as(self):
        """Prompt user for a path and save the editor contents."""
        path, _ = QFileDialog.getSaveFileName(
            self, "Save ASM Program", "", "ASM files (*.asm);;All files (*)"
        )
        if not path:
            return
        self._write_file(path)
        self._current_file_path = path
        self._update_title()

    def _write_file(self, path):
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.editor.toPlainText())
        except OSError as e:
            QMessageBox.critical(self, "Save Error", f"Could not save file:\n{e}")

    def _update_title(self):
        if self._current_file_path:
            name = os.path.basename(self._current_file_path)
            self.setWindowTitle(f"Program Editor — {name}")
        else:
            self.setWindowTitle("Program Editor")

    def assemble_program(self):
        asm_text = self.editor.toPlainText()
        if not asm_text.strip():
            QMessageBox.warning(self, "Empty", "Editor is empty.")
            return

        tmp_asm = None
        tmp_hex = None
        try:
            instructions = parser.parse_asm(asm_text)
            machine_code, _labels = encoder.encode_program(instructions)

            tmp_asm = tempfile.NamedTemporaryFile(delete=False, suffix=".asm", mode="w")
            tmp_asm.write(asm_text)
            tmp_asm.close()
            tmp_hex = tmp_asm.name.replace(".asm", ".hex")
            encoder.write_hex_file(machine_code, tmp_hex)

            self.hex_path = tmp_hex
            self.cpu.load_program(self.hex_path)
            QMessageBox.information(
                self, "Program Loaded",
                f"Assembled {len(machine_code)} instructions.",
            )
            self.accept()

        except AssemblerError as e:
            self.last_error = str(e)
            self.editor.highlight_error_line(e.line)
            QMessageBox.critical(self, "Assembler Error", str(e))

        except Exception as e:
            tb = traceback.format_exc()
            QMessageBox.critical(self, "Unexpected Error", f"{str(e)}\n\n{tb}")

        finally:
            if tmp_asm is not None:
                try:
                    os.unlink(tmp_asm.name)
                except OSError:
                    pass
