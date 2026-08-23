"""GUI Debugger panel with breakpoint management for SmOrSim."""

from enum import Enum, auto
from dataclasses import dataclass, field
from typing import List, Optional

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QComboBox,
    QSpinBox, QCheckBox, QGroupBox, QMessageBox,
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QColor


class BreakpointType(Enum):
    PC = auto()
    CLOCK = auto()
    REGISTER = auto()


@dataclass
class Breakpoint:
    bp_type: BreakpointType
    value: int
    enabled: bool = True
    register_index: Optional[int] = None
    hit_count: int = field(default=0, repr=False)

    def description(self) -> str:
        if self.bp_type == BreakpointType.PC:
            return f"PC == {self.value}"
        elif self.bp_type == BreakpointType.CLOCK:
            return f"Clock == {self.value}"
        elif self.bp_type == BreakpointType.REGISTER:
            return f"R{self.register_index} == 0x{self.value:04X}"
        return "?"


class DebuggerPanel(QWidget):
    """Breakpoint manager panel embedded in the main simulator window."""

    breakpoints_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._breakpoints: List[Breakpoint] = []
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(6)

        title = QLabel("Debugger — Breakpoints")
        title.setStyleSheet("font-weight: bold;")
        layout.addWidget(title)

        add_group = QGroupBox("Add Breakpoint")
        add_layout = QVBoxLayout(add_group)

        type_row = QHBoxLayout()
        type_row.addWidget(QLabel("Type:"))
        self._type_combo = QComboBox()
        self._type_combo.addItems(["PC Address", "Clock Cycle", "Register Value"])
        self._type_combo.currentIndexChanged.connect(self._on_type_changed)
        type_row.addWidget(self._type_combo)
        add_layout.addLayout(type_row)

        value_row = QHBoxLayout()
        self._reg_label = QLabel("Register:")
        self._reg_combo = QComboBox()
        self._reg_combo.addItems([f"R{i}" for i in range(8)])
        self._reg_label.setVisible(False)
        self._reg_combo.setVisible(False)
        value_row.addWidget(self._reg_label)
        value_row.addWidget(self._reg_combo)

        value_row.addWidget(QLabel("Value:"))
        self._value_spin = QSpinBox()
        self._value_spin.setRange(0, 65535)
        self._value_spin.setPrefix("0x")
        self._value_spin.setDisplayIntegerBase(16)
        value_row.addWidget(self._value_spin)
        add_layout.addLayout(value_row)

        self._add_btn = QPushButton("Add")
        self._add_btn.clicked.connect(self._add_breakpoint)
        add_layout.addWidget(self._add_btn)

        layout.addWidget(add_group)

        self._table = QTableWidget(0, 4)
        self._table.setHorizontalHeaderLabels(["En", "Type", "Condition", "Hits"])
        self._table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self._table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self._table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self._table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self._table.verticalHeader().setVisible(False)
        self._table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self._table)

        btn_row = QHBoxLayout()
        self._remove_btn = QPushButton("Remove Selected")
        self._remove_btn.clicked.connect(self._remove_selected)
        self._clear_btn = QPushButton("Clear All")
        self._clear_btn.clicked.connect(self._clear_all)
        btn_row.addWidget(self._remove_btn)
        btn_row.addWidget(self._clear_btn)
        layout.addLayout(btn_row)

    def _on_type_changed(self, index):
        is_register = (index == 2)
        self._reg_label.setVisible(is_register)
        self._reg_combo.setVisible(is_register)
        if index == 0:
            self._value_spin.setRange(0, 255)
            self._value_spin.setPrefix("")
            self._value_spin.setDisplayIntegerBase(10)
        elif index == 1:
            self._value_spin.setRange(0, 999999)
            self._value_spin.setPrefix("")
            self._value_spin.setDisplayIntegerBase(10)
        else:
            self._value_spin.setRange(0, 65535)
            self._value_spin.setPrefix("0x")
            self._value_spin.setDisplayIntegerBase(16)

    def _add_breakpoint(self):
        type_idx = self._type_combo.currentIndex()
        value = self._value_spin.value()

        if type_idx == 0:
            bp = Breakpoint(BreakpointType.PC, value)
        elif type_idx == 1:
            bp = Breakpoint(BreakpointType.CLOCK, value)
        else:
            reg_idx = self._reg_combo.currentIndex()
            bp = Breakpoint(BreakpointType.REGISTER, value, register_index=reg_idx)

        self._breakpoints.append(bp)
        self._refresh_table()
        self.breakpoints_changed.emit()

    def _remove_selected(self):
        rows = sorted(set(idx.row() for idx in self._table.selectedIndexes()), reverse=True)
        for row in rows:
            if 0 <= row < len(self._breakpoints):
                self._breakpoints.pop(row)
        self._refresh_table()
        self.breakpoints_changed.emit()

    def _clear_all(self):
        self._breakpoints.clear()
        self._refresh_table()
        self.breakpoints_changed.emit()

    def _refresh_table(self):
        self._table.setRowCount(len(self._breakpoints))
        for i, bp in enumerate(self._breakpoints):
            cb = QCheckBox()
            cb.setChecked(bp.enabled)
            cb.stateChanged.connect(lambda state, idx=i: self._toggle_bp(idx, state))
            cb_widget = QWidget()
            cb_layout = QHBoxLayout(cb_widget)
            cb_layout.addWidget(cb)
            cb_layout.setAlignment(Qt.AlignCenter)
            cb_layout.setContentsMargins(0, 0, 0, 0)
            self._table.setCellWidget(i, 0, cb_widget)

            type_name = bp.bp_type.name
            self._table.setItem(i, 1, QTableWidgetItem(type_name))
            self._table.setItem(i, 2, QTableWidgetItem(bp.description()))
            self._table.setItem(i, 3, QTableWidgetItem(str(bp.hit_count)))

    def _toggle_bp(self, idx, state):
        if 0 <= idx < len(self._breakpoints):
            self._breakpoints[idx].enabled = (state == Qt.Checked)
            self.breakpoints_changed.emit()

    def add_pc_breakpoint(self, address: int):
        """Programmatically add a PC breakpoint (e.g. from IMEM table click)."""
        for bp in self._breakpoints:
            if bp.bp_type == BreakpointType.PC and bp.value == address:
                return
        bp = Breakpoint(BreakpointType.PC, address)
        self._breakpoints.append(bp)
        self._refresh_table()
        self.breakpoints_changed.emit()

    def remove_pc_breakpoint(self, address: int):
        """Remove a PC breakpoint by address."""
        self._breakpoints = [
            bp for bp in self._breakpoints
            if not (bp.bp_type == BreakpointType.PC and bp.value == address)
        ]
        self._refresh_table()
        self.breakpoints_changed.emit()

    def has_pc_breakpoint(self, address: int) -> bool:
        return any(
            bp.bp_type == BreakpointType.PC and bp.value == address and bp.enabled
            for bp in self._breakpoints
        )

    def check_breakpoint(self, pc: int, clock: int, registers: list) -> Optional[Breakpoint]:
        """Check if any enabled breakpoint is hit given the current CPU state.
        Returns the first matching breakpoint, or None."""
        for bp in self._breakpoints:
            if not bp.enabled:
                continue
            hit = False
            if bp.bp_type == BreakpointType.PC and pc == bp.value:
                hit = True
            elif bp.bp_type == BreakpointType.CLOCK and clock == bp.value:
                hit = True
            elif bp.bp_type == BreakpointType.REGISTER:
                if bp.register_index is not None and registers[bp.register_index] == bp.value:
                    hit = True
            if hit:
                bp.hit_count += 1
                self._refresh_table()
                return bp
        return None

    @property
    def breakpoints(self) -> List[Breakpoint]:
        return self._breakpoints
