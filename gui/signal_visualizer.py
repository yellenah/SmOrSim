from PyQt5.QtWidgets import QWidget
from PyQt5.QtGui import QPainter, QPen, QColor
from PyQt5.QtCore import Qt, QPoint, QRect


class SignalVisualizer(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.lines = {}           # { signal_name: [((x1,y1),(x2,y2)), ...] }
        self.signals_state = {}
        self._z_flag_value = False
        self.line_width = 3
        self.data_color = QColor("#00A0A0")      # data paths
        self.control_color = QColor("#00D000")   # control signals
        self.z_active_color = QColor("#00D000")  # Z=1 (result is zero)
        self.z_inactive_color = QColor("#D00000")  # Z=0 (result is non-zero)
        self.inactive_color = QColor(0, 0, 0)

        self.data_signals = {
            "ALU_out", "T_ALUout", "rdINS", "MX_B_IMM", "LD", "ST",
            "MXA_R0", "MXA_R1", "MXA_R2", "MXA_R3", "MXA_R4", "MXA_R5", "MXA_R6", "MXA_R7",
            "MXB_R0", "MXB_R1", "MXB_R2", "MXB_R3", "MXB_R4", "MXB_R5", "MXB_R6", "MXB_R7",
            "ldINS", "bus", "DATAMEM_out", "REGS_out", "MX_A_bus", "MX_B_bus", "A_out", "ALU_op",
            "IR_adr_j", "MP0_out", "BRANCH_ADD", "ALU_aktivno"
        }

        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_TranslucentBackground)


    def set_line_map(self, mapping):
        """Set static layout of lines (connections)."""
        self.lines = mapping
        self.update()

    def update_signals(self, signals):
        """Update which signals are active."""
        self.signals_state.clear()

        self._z_flag_value = signals.get("ALU_Z", False)

        for key in ["reads", "write", "alu", "mem_access", "opcode"]:
            if signals.get(key):
                self.signals_state[key] = True

        dec_sig = signals.get("decoder_signal")
        if dec_sig:
            self.signals_state[dec_sig] = True

        for key, val in signals.items():
            if isinstance(val, bool) and val:
                self.signals_state[key] = True

        for name in signals.get("visual_active", []):
            self.signals_state[name] = True

        # Always show ALU_Z line (with color based on flag value)
        self.signals_state["ALU_Z"] = True

        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        active_keys = [k for k, v in self.signals_state.items()
                       if v not in (None, [], "", {})]

        for name, segs in self.lines.items():
            if name not in active_keys:
                continue

            if name == "ALU_Z":
                color = self.z_active_color if self._z_flag_value else self.z_inactive_color
            elif name in self.data_signals:
                color = self.data_color
            else:
                color = self.control_color

            pen = QPen(color, self.line_width)
            painter.setPen(pen)

            for (x1, y1), (x2, y2) in segs:
                painter.drawLine(QPoint(x1, y1), QPoint(x2, y2))

        painter.end()
