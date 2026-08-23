import sys
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QPushButton,
    QVBoxLayout, QHBoxLayout, QLabel, QTableWidget,
    QTableWidgetItem, QHeaderView, QTextEdit, QFileDialog,
    QTabWidget,
)
from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtGui import QColor
from gui.asm_editor import AsmEditorDialog
from gui.signal_visualizer import SignalVisualizer
from cpu.core import CPU
from gui.value_overlay import ValueOverlay
from gui.llm_panel import LLMPanel
from gui.debugger_panel import DebuggerPanel
from gui.schematic_config import (
    MEMORY_TABLE_ROWS,
    RUN_TIMER_MS,
    SCHEMATIC_HEIGHT,
    SCHEMATIC_WIDTH,
    SIGNAL_LINE_MAP,
    VALUE_POSITIONS,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from gui.decoder_overlay import DecoderOverlay
from gui.schematic_widget import SchematicWidget


class CPUSimulatorGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.cpu = CPU()
        self.setWindowTitle("SmOrSim")
        self.setGeometry(100, 100, WINDOW_WIDTH, WINDOW_HEIGHT)

        container = QWidget()
        layout = QHBoxLayout(container)
        self.setCentralWidget(container)

        left_layout = QVBoxLayout()
        self.schematic = SchematicWidget()
        left_layout.addWidget(self.schematic)

        self.value_positions = dict(VALUE_POSITIONS)

        self.visualizer = SignalVisualizer(self.schematic)
        self.visualizer.setGeometry(0, 0, SCHEMATIC_WIDTH, SCHEMATIC_HEIGHT)
        self.visualizer.set_line_map(dict(SIGNAL_LINE_MAP))
        self.visualizer.raise_()

        self.decoder_overlay = DecoderOverlay(self.schematic)
        self.decoder_overlay.setGeometry(0, 0, SCHEMATIC_WIDTH, SCHEMATIC_HEIGHT)
        self.decoder_overlay.raise_()

        self.value_overlay = ValueOverlay(self.schematic)
        self.value_overlay.setGeometry(0, 0, SCHEMATIC_WIDTH, SCHEMATIC_HEIGHT)
        self.value_overlay.raise_()

        btn_layout = QHBoxLayout()
        self.load_btn = QPushButton("Program")
        self.load_data_btn = QPushButton("Load Data")
        self.instr_back_btn = QPushButton("Instr--")
        self.clk_back_btn = QPushButton("CLK--")
        self.clk_btn = QPushButton("CLK++")
        self.step_btn = QPushButton("Instr++")
        self.run_btn = QPushButton("Run")
        self.reset_btn = QPushButton("Reset")
        self.ai_btn = QPushButton("AI Assistant")

        btn_layout.addWidget(self.load_btn)
        btn_layout.addWidget(self.load_data_btn)
        btn_layout.addWidget(self.instr_back_btn)
        btn_layout.addWidget(self.clk_back_btn)
        btn_layout.addWidget(self.clk_btn)
        btn_layout.addWidget(self.step_btn)
        btn_layout.addWidget(self.run_btn)
        btn_layout.addWidget(self.reset_btn)
        btn_layout.addWidget(self.ai_btn)

        left_layout.addLayout(btn_layout)

        info_layout = QHBoxLayout()
        self.phase_label = QLabel("Phase: FETCH")
        self.clk_label = QLabel("Clock: 0")
        info_layout.addWidget(self.phase_label)
        info_layout.addWidget(self.clk_label)
        left_layout.addLayout(info_layout)

        layout.addLayout(left_layout)

        right_layout = QVBoxLayout()

        self.reg_table = QTableWidget(8, 2)
        self.reg_table.setHorizontalHeaderLabels(["Register", "Value"])
        self.reg_table.verticalHeader().setVisible(False)
        self.reg_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        right_layout.addWidget(QLabel("Registers"))
        right_layout.addWidget(self.reg_table)

        self.signal_log = QTextEdit()
        self.signal_log.setReadOnly(True)
        right_layout.addWidget(QLabel("Signals / Execution Log:"))
        right_layout.addWidget(self.signal_log)

        right_tabs = QTabWidget()
        right_tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #ccc;
                border-top: none;
            }
            QTabBar::tab {
                padding: 6px 16px;
                margin-right: 2px;
                border: 1px solid #ccc;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                background: #f0f0f0;
            }
            QTabBar::tab:selected {
                background: white;
                border-bottom: 1px solid white;
            }
        """)

        mem_tab = QWidget()
        mem_layout = QVBoxLayout(mem_tab)
        mem_layout.setContentsMargins(0, 4, 0, 0)

        self.imem_table = QTableWidget(MEMORY_TABLE_ROWS, 2)
        self.imem_table.setHorizontalHeaderLabels(["Addr (IMEM)", "Instr"])
        self.imem_table.verticalHeader().setVisible(False)
        self.imem_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.imem_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.imem_table.doubleClicked.connect(self._on_imem_double_click)
        mem_layout.addWidget(QLabel(f"Instruction Memory (first {MEMORY_TABLE_ROWS} words)"))
        mem_layout.addWidget(self.imem_table)

        self.dmem_table = QTableWidget(MEMORY_TABLE_ROWS, 2)
        self.dmem_table.setHorizontalHeaderLabels(["Addr (DMEM)", "Data"])
        self.dmem_table.verticalHeader().setVisible(False)
        self.dmem_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        mem_layout.addWidget(QLabel(f"Data Memory (first {MEMORY_TABLE_ROWS} words)"))
        mem_layout.addWidget(self.dmem_table)

        right_tabs.addTab(mem_tab, "Memory")

        self.debugger_panel = DebuggerPanel()
        right_tabs.addTab(self.debugger_panel, "Debugger")

        right_layout.addWidget(right_tabs)

        layout.addLayout(right_layout)

        self.llm_panel = LLMPanel(self.cpu)

        self.load_btn.clicked.connect(self.load_program)
        self.clk_btn.clicked.connect(self.clock_once)
        self.step_btn.clicked.connect(self.step_instruction)
        self.run_btn.clicked.connect(self.run_program)
        self.reset_btn.clicked.connect(self.reset)
        self.instr_back_btn.clicked.connect(self.instr_backward)
        self.clk_back_btn.clicked.connect(self.clock_backward)
        self.load_data_btn.clicked.connect(self.load_data_memory)
        self.ai_btn.clicked.connect(self.toggle_ai_assistant)

        self.timer = QTimer()
        self.timer.timeout.connect(self._run_tick)
        self.running = False
        self._bp_skip_first = False

        self.refresh_registers()
        self.refresh_memory()
        self.update_status_labels()
        self.visualizer.update_signals(self.cpu.cu.signals)


    def _stop_running(self):
        """Stop the run timer and reset the Run/Pause button."""
        if self.running:
            self.timer.stop()
            self.running = False
            self.run_btn.setText("Run")

    def toggle_ai_assistant(self):
        """Show or hide the AI Teaching Assistant window."""
        if self.llm_panel.isVisible():
            self.llm_panel.hide()
        else:
            self.llm_panel.show()
            self.llm_panel.raise_()
            self.llm_panel.activateWindow()

    def load_program(self):
        """Open the ASM editor popup. If user assembled+loaded, refresh views."""
        dlg = AsmEditorDialog(self.cpu)
        dlg.exec_()
        self.refresh_memory()
        self.refresh_registers()
        self.update_status_labels()
        self.visualizer.update_signals(self.cpu.cu.signals)
        if getattr(self.cpu, "last_program_path", None):
            self.signal_log.append(f"Program loaded: {self.cpu.last_program_path}\n")
        if hasattr(dlg, "editor"):
            source = dlg.editor.toPlainText()
            if source.strip():
                self.llm_panel.set_program_source(source)
        if hasattr(dlg, "last_error"):
            self.llm_panel.set_last_error(dlg.last_error)

    def load_data_memory(self):
        """Open file dialog to load data memory from a hex file."""
        hex_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Data Memory File",
            "",
            "Hex files (*.hex *.txt);;All files (*)"
        )
        if not hex_path:
            return  # user cancelled
        try:
            self.cpu.dmem.load_data(hex_path)
            self.signal_log.append(f"Loaded data memory from: {hex_path}\n")
            self.refresh_memory()  # update DMEM
        except Exception as e:
            self.signal_log.append(f"Failed to load data memory: {e}\n")

    def clock_once(self):
        """Perform one micro-cycle (CLK++)."""
        self.value_overlay.show()

        if not self.cpu.cu.running:
            self.signal_log.append("HALT reached. Reset to rerun.")
            self._stop_running()
            return

        signals = self.cpu.clock_forward()
        if not signals:
            return

        self.visualizer.update_signals(signals)
        self.cpu.cycles = self.cpu.cu.cycle
        self.refresh_registers()
        self.refresh_memory()
        self.update_status_labels()

        op = signals.get("opcode", "?")
        phase = signals.get("phase", "?")
        cycle = signals.get("cycle", 0)
        pc_before = signals.get("PC_before", 0)
        pc_after = signals.get("PC_after", 0)
        reads = signals.get("reads", [])
        write = signals.get("write")
        alu = signals.get("alu")
        mem = signals.get("mem_access")
        active = signals.get("active_units", [])

        entry = f"[Cycle {cycle:03}] PHASE {phase} | {op} | PC {pc_before}->{pc_after}\n"
        if reads: entry += f"   Reads: {reads}\n"
        if write: entry += f"   Write: {write}\n"
        if alu: entry += f"   ALU: {alu}\n"
        if mem: entry += f"   MEM: {mem}\n"
        entry += f"   Active: {active}\n"
        self.signal_log.append(entry)
        self.signal_log.ensureCursorVisible()
        self.update_value_overlay()

        if not self.cpu.cu.running:
            self.signal_log.append("HALT reached. Reset to rerun.")
            self._stop_running()

    def step_instruction(self):
        """Perform a full 3-phase instruction."""
        self.value_overlay.show()
        if not self.cpu.cu.running:
            self.signal_log.append("HALT reached. Reset to rerun.")
            return

        collected = []
        start_cycle = self.cpu.cu.cycle

        while self.cpu.cu.running:
            s = self.cpu.clock_forward()
            collected.append(s)
            if self.cpu.cu.next_phase == "FETCH" and self.cpu.cu.phase == "WRITE":
                break

        last = collected[-1] if collected else self.cpu.cu.signals
        self.visualizer.update_signals(last)
        self.cpu.cycles = self.cpu.cu.cycle
        self.refresh_registers()
        self.refresh_memory()
        self.update_status_labels()
        self.update_value_overlay()

        op = next((s.get("opcode") for s in collected if s.get("opcode")), "?")
        entry = f"=== Instruction {op} (cycles {start_cycle+1}-{self.cpu.cu.cycle}) ===\n"
        for s in collected:
            ph = s.get("phase")
            alu = s.get("alu")
            mem = s.get("mem_access")
            wr = s.get("write")
            rd = s.get("reads", [])
            entry += f"  • {ph}: "
            parts = []
            if rd: parts.append(f"Rds {rd}")
            if wr: parts.append(f"Wr {wr}")
            if alu: parts.append(f"ALU {alu}")
            if mem: parts.append(f"MEM {mem}")
            entry += ", ".join(parts) + "\n"
        self.signal_log.append(entry)
        self.signal_log.ensureCursorVisible()

    def clock_backward(self):
        """Go one micro-step back (CLK--)."""
        self.value_overlay.show()
        restored_signals = self.cpu.clock_backward()
        if restored_signals is None:
            self.signal_log.append("No previous state to revert to.")
            return

        self.visualizer.update_signals(restored_signals)
        self.refresh_registers()
        self.refresh_memory()
        self.update_status_labels()
        self.update_value_overlay()

        self.signal_log.append(f"Reverted one micro-cycle. Phase={self.cpu.cu.phase}, PC={self.cpu.cu.PC}\n")
        self.signal_log.ensureCursorVisible()

    def instr_backward(self):
        """Undo the last instruction."""
        self.value_overlay.show()
        start_len = len(self.cpu.state_stack)
        restored_signals = self.cpu.instr_backward()
        end_len = len(self.cpu.state_stack)
        undone = start_len - end_len
        if restored_signals is None:
            self.signal_log.append("No previous instruction to revert to.\n")
            return

        self.visualizer.update_signals(restored_signals)
        self.refresh_registers()
        self.refresh_memory()
        self.update_status_labels()
        self.update_value_overlay()
        self.signal_log.append(
            f"Reverted one instruction ({undone} micro-steps). "
            f"Now at Phase={self.cpu.cu.phase}, PC={self.cpu.cu.PC}\n"
        )
        self.signal_log.ensureCursorVisible()

    def _on_imem_double_click(self, index):
        """Toggle a PC breakpoint on the double-clicked IMEM row."""
        row = index.row()
        if self.debugger_panel.has_pc_breakpoint(row):
            self.debugger_panel.remove_pc_breakpoint(row)
        else:
            self.debugger_panel.add_pc_breakpoint(row)
        self._highlight_breakpoint_rows()

    def _highlight_breakpoint_rows(self):
        """Color IMEM table rows that have active PC breakpoints."""
        bp_color = QColor(255, 80, 80, 60)
        for row in range(self.imem_table.rowCount()):
            color = bp_color if self.debugger_panel.has_pc_breakpoint(row) else QColor(255, 255, 255, 0)
            for col in range(self.imem_table.columnCount()):
                item = self.imem_table.item(row, col)
                if item:
                    item.setBackground(color)

    def _run_tick(self):
        """Single tick of the Run timer — executes one micro-cycle and checks breakpoints."""
        if not self.cpu.cu.running:
            self.signal_log.append("HALT reached. Reset to rerun.")
            self._stop_running()
            return

        if self._bp_skip_first:
            self._bp_skip_first = False
        else:
            bp = self.debugger_panel.check_breakpoint(
                self.cpu.cu.PC, self.cpu.cu.cycle, self.cpu.registers.regs
            )
            if bp is not None:
                self.signal_log.append(
                    f"*** BREAKPOINT HIT: {bp.description()} ***\n"
                )
                self._stop_running()
                return

        self.clock_once()

    def run_program(self):
        self.value_overlay.show()
        if self.running:
            self._stop_running()
            return
        self._bp_skip_first = True
        self.running = True
        self.run_btn.setText("Pause")
        self.timer.start(RUN_TIMER_MS)

    def reset(self):
        """Reset CPU; re-load last program if available; refresh GUI."""
        last_path = getattr(self.cpu, "last_program_path", None)
        self.cpu.reset()
        if last_path:
            try:
                self.cpu.load_program(last_path)  # reload program on reset
                self.signal_log.append(f"Reloaded program: {last_path}\n")
            except Exception as e:
                self.signal_log.append(f"Could not reload program: {e}\n")

        if self.running:
            self._stop_running()
            return

        self.refresh_registers()
        self.refresh_memory()
        self.signal_log.clear()
        self.update_status_labels()
        self.visualizer.update_signals(self.cpu.cu.signals)  # <<< overlay sync at reset
        self.value_overlay.hide()

    def update_status_labels(self):
        phase = self.cpu.cu.phase
        if phase is None:
            text = "Phase: —"
        elif phase == "FETCH":
            text = "Phase: FETCH/DECODE"
        else:
            text = f"Phase: {phase}"
        self.phase_label.setText(text)
        self.clk_label.setText(f"Clock: {self.cpu.cu.cycle}")
        active_mnem = self.cpu.cu.signals.get("opcode")
        self.decoder_overlay.set_active(active_mnem)

    def refresh_registers(self):
        for i, val in enumerate(self.cpu.registers.regs):
            self.reg_table.setItem(i, 0, QTableWidgetItem(f"R{i}"))
            self.reg_table.setItem(i, 1, QTableWidgetItem(f"{val:04X} ({val})"))

    def refresh_memory(self):
        """Update both instruction and data memory tables."""
        imem = self.cpu.imem.data[:MEMORY_TABLE_ROWS]
        for i, val in enumerate(imem):
            self.imem_table.setItem(i, 0, QTableWidgetItem(str(i)))
            self.imem_table.setItem(i, 1, QTableWidgetItem(f"{val:04X}"))

        dmem = self.cpu.dmem.data[:MEMORY_TABLE_ROWS]
        for i, val in enumerate(dmem):
            self.dmem_table.setItem(i, 0, QTableWidgetItem(str(i)))
            self.dmem_table.setItem(i, 1, QTableWidgetItem(f"{val:04X}"))

        self._highlight_breakpoint_rows()

    def update_value_overlay(self):
        vals = {
            "PC": (self.value_positions["PC"][0], self.value_positions["PC"][1], f"{self.cpu.cu.PC:04X}"),

            "IR": (self.value_positions["IR"][0], self.value_positions["IR"][1], f"{self.cpu.cu.IR:04X}"),

            "ADD1out": (self.value_positions["ADD1out"][0], self.value_positions["ADD1out"][1], f"{(self.cpu.cu.PC + self.cpu.cu.imm6) & 0xFFFF:04X}"),

            "A": (self.value_positions["A"][0], self.value_positions["A"][1], f"{self.cpu.cu.A:04X}"),

            "ALU_A": (self.value_positions["ALU_A"][0], self.value_positions["ALU_A"][1],
                      f"{self.cpu.cu.rs if self.cpu.cu.signals['MX_A_RS1'] else self.cpu.cu.regs.read(0):04X}"),

            "DataMemDI": (self.value_positions["DataMemDI"][0], self.value_positions["DataMemDI"][1],
                      f"{self.cpu.cu.rs if self.cpu.cu.signals['MX_A_RS1'] else self.cpu.cu.regs.read(0):04X}"),

            "ALU_B": (self.value_positions["ALU_B"][0], self.value_positions["ALU_B"][1],
                      f"{self.cpu.cu.rt if self.cpu.cu.signals['MX_B_RS2'] else self.cpu.cu.regs.read(0):04X}"),

            "DataMemA": (self.value_positions["DataMemA"][0], self.value_positions["DataMemA"][1],
                      f"{(self.cpu.cu.rt + self.cpu.cu.imm6) & 0xFFFF if self.cpu.cu.signals['MX_B_RS2'] else (self.cpu.cu.regs.read(0) + self.cpu.cu.imm6) & 0xFFFF:04X}"),

            "BUS_ALUout": (self.value_positions["BUS_ALUout"][0], self.value_positions["BUS_ALUout"][1],
                         f"{self.cpu.cu.A if self.cpu.cu.signals['T_ALUout'] else (self.cpu.cu.signals['BUS_MEMout_val'] if self.cpu.cu.signals['T_MEMout'] else 0):04X}"),

            "BUS_MEMout": (self.value_positions["BUS_MEMout"][0], self.value_positions["BUS_MEMout"][1],
                           f"{self.cpu.cu.A if self.cpu.cu.signals['T_ALUout'] else (self.cpu.cu.signals['BUS_MEMout_val'] if self.cpu.cu.signals['T_MEMout'] else 0):04X}"),
        }

        self.value_overlay.set_values(vals)

def main():
    app = QApplication(sys.argv)
    window = CPUSimulatorGUI()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
