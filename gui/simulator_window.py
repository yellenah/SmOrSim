import sys, os
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QPushButton,
    QVBoxLayout, QHBoxLayout, QLabel, QTableWidget,
    QTableWidgetItem, QHeaderView, QTextEdit, QFileDialog
)
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt, QTimer
from gui.asm_editor import AsmEditorDialog
from gui.signal_visualizer import SignalVisualizer
from cpu.core import CPU
from gui.value_overlay import ValueOverlay


class CPUSimulatorGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.cpu = CPU()
        self.setWindowTitle("SmOrSim")
        self.setGeometry(100, 100, 1100, 700)

        container = QWidget()
        layout = QHBoxLayout(container)
        self.setCentralWidget(container)

        left_layout = QVBoxLayout()
        self.schematic = QLabel()
        schematic_path = os.path.join(os.path.dirname(__file__), "v17.png")
        pix = QPixmap(schematic_path)

        if pix.isNull():
            self.schematic.setText("schematic.png not found")
            self.schematic.setAlignment(Qt.AlignCenter)
        else:
            self.schematic.setPixmap(pix)

        self.schematic.setFixedSize(1165, 745)
        self.schematic.setAlignment(Qt.AlignCenter)
        left_layout.addWidget(self.schematic)

        self.value_positions = {
            "PC": (148, 164),
            "IR": (227, 290),
            "ADD1out": (410, 683),
            "A": (775, 450),
            "ALU_A": (686, 298),
            "DataMemDI": (875, 574),
            "ALU_B": (797, 298),
            "DataMemA": (875, 672),
            "BUS_ALUout": (404, 457),
            "BUS_MEMout": (1094, 430),
        }

        self.visualizer = SignalVisualizer(self.schematic)
        self.visualizer.setGeometry(0, 0, self.schematic.width(), self.schematic.height())  # <<< fixed
        self.visualizer.set_line_map({
            "rdINS": [((116, 171), (116 + 85, 171))],       # PC → INS_MEM address
            "ldINS": [((115, 238), (115 + 85, 238))],       # INS_MEM.DO → IR
            "ldIR": [((281, 238), (281 + 24, 238))],
            "DC2_in":  [((53, 572), (53 + 25, 572))],       # IR.code DC
            "DC2_ena": [((118, 663), (118, 663 + 18))],
            "MP1_rs1": [((700, 199), (700 + 25, 199))],
            "MP1_rs2": [((784, 199), (784 + 25, 199))],
            "ALU_op": [((827, 344), (827 + 25, 344))],      # IR.code tj ulaz u ALU.op
            "ALU_aktivno": [((676, 397), (676 + 80, 397)),  # od z do A
                ((757, 383), (757, 382 + 25))],
            "A_ld": [((796, 423), (796 + 25, 423))],

            "ALU_out": [((658, 455), (658, 455 + 12))],

            "incPC": [((281, 163), (281 + 24, 163))],
            "DC1_dst": [((118, 424), (118, 424 + 18))],
            "DC1_ir": [((53, 375), (53 + 25, 375))],

            "IR_rs1": [((315, 270), (365, 270))],
            "IR_rs2": [((315, 280), (365, 280))],
            "IR_rd": [((315, 260), (365, 260))],
            "IR_imm": [((315, 320), (365, 320))],

            "DEC_ADD": [((157, 478), (183, 478))],
            "DEC_SUB": [((157, 490), (183, 490))],
            "DEC_AND": [((157, 502), (183, 502))],
            "DEC_OR": [((157, 514), (183, 514))],
            "DEC_XOR": [((157, 526), (183, 526))],
            "DEC_SLL": [((157, 538), (183, 538))],
            "DEC_LD": [((157, 550), (183, 550))],
            "DEC_ST": [((157, 562), (183, 562))],
            "DEC_BEQ": [((157, 574), (183, 574))],
            "DEC_BNEQ": [((157, 586), (183, 586))],
            "DEC_BLT": [((157, 598), (183, 598))],
            "DEC_BEGT": [((157, 610), (183, 610))],
            "DEC_J": [((157, 622), (183, 622))],
            "DEC_MOV": [((157, 634), (183, 634))],
            "DEC_NOT": [((157, 646), (183, 646))],
            "DEC_HALT": [((157, 658), (183, 658))],

            "ldR0": [((485, 64), (485 + 5, 64)), ((490, 64), (490, 64 + 37)), ((158, 331), (158 + 24, 331))],
            "ldR1": [((576, 64), (576 + 5, 64)), ((581, 64), (581, 64 + 37)), ((158, 343), (158 + 24, 343))],
            "ldR2": [((667, 64), (667 + 5, 64)), ((672, 64), (672, 64 + 37)), ((158, 355), (158 + 24, 355))],
            "ldR3": [((758, 64), (758 + 5, 64)), ((763, 64), (763, 64 + 37)), ((158, 367), (158 + 24, 367))],
            "ldR4": [((849, 64), (849 + 5, 64)), ((854, 64), (854, 64 + 37)), ((158, 379), (158 + 24, 379))],
            "ldR5": [((940, 64), (940 + 5, 64)), ((945, 64), (945, 64 + 37)), ((158, 391), (158 + 24, 391))],
            "ldR6": [((1031, 64), (1031 + 5, 64)), ((1036, 64), (1036, 64 + 37)), ((158, 403), (158 + 24, 403))],
            "ldR7": [((1122, 64), (1122 + 5, 64)), ((1127, 64), (1127, 64 + 37)), ((158, 415), (158 + 24, 415))],

            "bus": [
                ((395, 467), (395 + 262, 467)),     # horizontal line, three-state buffer
                ((395, 26), (395, 26 + 440)),
                ((395, 26), (395 + 743, 26)),
                ((1138, 26), (1138, 26 + 418)),
                ((446, 26), (446, 26 + 23)),    # to R0
                ((538, 26), (538, 26 + 23)),    # to R1
                ((628, 26), (628, 26 + 23)),    # to R2
                ((719, 26), (719, 26 + 23)),    # to R3
                ((810, 26), (810, 26 + 23)),    # to R4
                ((899, 26), (899, 26 + 23)),    # to R5
                ((993, 26), (993, 26 + 23)),    # to R6
                ((1082, 26), (1082, 26 + 23)),  # to R7
            ],

            "DATAMEM_out": [
                ((1025, 583), (1025 + 113, 583)),
                ((1138, 464), (1138, 464 + 118)),
            ],

            "T_MEMout": [
                ((1138, 446), (1138 + 12, 446)),  # three-state buffer
            ],

            "REGS_out": [
                # register outputs
                ((446, 79), (446, 79 + 22)),
                ((538, 79), (538, 79 + 22)),
                ((627, 79), (627, 79 + 22)),
                ((719, 79), (719, 79 + 22)),
                ((810, 79), (810, 79 + 22)),
                ((899, 79), (899, 79 + 22)),
                ((993, 79), (993, 79 + 22)),
                ((1082, 79), (1082, 79 + 22)),
                # mx inputs right
                ((596, 156 + 1), (596 + 23, 156 + 1)),
                ((596, 168 + 1), (596 + 23, 168 + 1)),
                ((596, 180 + 1), (596 + 23, 180 + 1)),
                ((596, 192 + 1), (596 + 23, 192 + 1)),
                ((596, 204 + 1), (596 + 23, 204 + 1)),
                ((596, 216 + 1), (596 + 23, 216 + 1)),
                ((596, 228 + 1), (596 + 23, 228 + 1)),
                ((596, 240 + 1), (596 + 23, 240 + 1)),
                # mx inputs left
                ((890, 156 + 1), (890 + 23, 156 + 1)),
                ((890, 168 + 1), (890 + 23, 168 + 1)),
                ((890, 180 + 1), (890 + 23, 180 + 1)),
                ((890, 192 + 1), (890 + 23, 192 + 1)),
                ((890, 204 + 1), (890 + 23, 204 + 1)),
                ((890, 216 + 1), (890 + 23, 216 + 1)),
                ((890, 228 + 1), (890 + 23, 228 + 1)),
                ((890, 240 + 1), (890 + 23, 240 + 1)),
            ],

            "MX_A_RS1": [((700 + 1, 199), (700 + 24, 199))],
            "MX_A_bus": [
                ((661, 251), (661, 251 + 23)),      # vertical line
                ((601, 276), (601 + 118, 276)),     # horizontal small
                ((601, 276), (601, 276 + 307)),     # horizontal big
                ((601, 583), (601 + 323, 583)),     # to datamem
                ((719, 276), (719, 276 + 26)),      # input to ALU
            ],

            "MX_B_RS2": [
                ((784 + 1, 199), (784 + 24, 199))
            ],
            "MX_B_bus": [
                ((848, 251), (848, 251 + 23)),      # vertical small
                ((790, 276), (790 + 117, 276)),     # horizontal
                ((907, 276), (907, 276 + 249)),
                ((693, 525), (693 + 213, 525)),
                ((693, 526), (693, 526 + 143)),
                ((693, 669), (693 + 23, 669)),
                ((790, 276), (790, 276 + 26)),      # ALU input
            ],

            "A_out": [
                ((757, 438), (757, 438 + 28)),      # A downwards
                ((676, 467), (676 + 81, 467)),      # A to ALUout
            ],

            "ldPC": [((281, 174), (281 + 24, 174))],

            "ST": [
                # bottom ext
                ((591, 698), (591 + 25, 698)),
                ((691, 698), (691 + 26, 698)),
                # add input
                ((807, 682), (807 + 118, 682)),
            ],

            "LD": [
                # right mx
                ((848, 251), (848, 251 + 23)),
                ((848, 276), (848 + 59, 276)),
                ((907, 276), (907, 276 + 249)),
                ((693, 525), (693 + 213, 525)),
                ((693, 526), (693, 526 + 143)),
                ((693, 669), (693 + 23, 669)),
                # bottom ext
                ((591, 698), (591 + 25, 698)),
                ((691, 698), (691 + 26, 698)),
                # add in
                ((807, 682), (807 + 118, 682)),
            ],

            # J
            "MP0_mx1": [((281, 110), (281 + 24, 110))],
            "MP0_out": [
                ((241, 130), (241, 130 + 24)),
                ((224, 76), (224, 76 + 15)),
                ((263, 76), (263, 76 + 15)),
            ],

            "BRANCH_ADD": [
                ((190, 705), (190 + 24, 705)),      # ulaz EXT
                ((290, 706), (290 + 24, 706)),      # izlaz EXT
                ((290, 677), (290 + 24, 677)),      # PC
                ((405, 689), (405 + 24, 689)),      # ADDout
            ]

        })
        self.visualizer.raise_()

        self.value_overlay = ValueOverlay(self.schematic)
        self.value_overlay.setGeometry(0, 0, self.schematic.width(), self.schematic.height())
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

        btn_layout.addWidget(self.load_btn)
        btn_layout.addWidget(self.load_data_btn)
        btn_layout.addWidget(self.instr_back_btn)
        btn_layout.addWidget(self.clk_back_btn)
        btn_layout.addWidget(self.clk_btn)
        btn_layout.addWidget(self.step_btn)
        btn_layout.addWidget(self.run_btn)
        btn_layout.addWidget(self.reset_btn)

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

        self.imem_table = QTableWidget(32, 2)
        self.imem_table.setHorizontalHeaderLabels(["Addr (IMEM)", "Instr"])
        self.imem_table.verticalHeader().setVisible(False)
        self.imem_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        right_layout.addWidget(QLabel("Instruction Memory (first 32 words)"))
        right_layout.addWidget(self.imem_table)

        self.dmem_table = QTableWidget(32, 2)
        self.dmem_table.setHorizontalHeaderLabels(["Addr (DMEM)", "Data"])
        self.dmem_table.verticalHeader().setVisible(False)
        self.dmem_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        right_layout.addWidget(QLabel("Data Memory (first 32 words)"))
        right_layout.addWidget(self.dmem_table)

        layout.addLayout(right_layout)

        self.load_btn.clicked.connect(self.load_program)
        self.clk_btn.clicked.connect(self.clock_once)
        self.step_btn.clicked.connect(self.step_instruction)
        self.run_btn.clicked.connect(self.run_program)
        self.reset_btn.clicked.connect(self.reset)
        self.instr_back_btn.clicked.connect(self.instr_backward)
        self.clk_back_btn.clicked.connect(self.clock_backward)
        self.load_data_btn.clicked.connect(self.load_data_memory)

        self.timer = QTimer()
        self.timer.timeout.connect(self.clock_once)
        self.running = False

        self.refresh_registers()
        self.refresh_memory()
        self.update_status_labels()
        self.visualizer.update_signals(self.cpu.cu.signals)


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
            self.timer.stop()
            self.running = False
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

    def run_program(self):
        self.value_overlay.show()
        if self.running:
            self.timer.stop()
            self.running = False
            self.run_btn.setText("Run")
            return
        self.running = True
        self.run_btn.setText("Pause")
        self.timer.start(300)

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
            self.timer.stop()
            self.running = False
            self.run_btn.setText("Run")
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

    def refresh_registers(self):
        for i, val in enumerate(self.cpu.registers.regs):
            self.reg_table.setItem(i, 0, QTableWidgetItem(f"R{i}"))
            self.reg_table.setItem(i, 1, QTableWidgetItem(f"{val:04X} ({val})"))

    def refresh_memory(self):
        """Update both instruction and data memory tables."""
        imem = self.cpu.imem.data[:32]
        for i, val in enumerate(imem):
            self.imem_table.setItem(i, 0, QTableWidgetItem(str(i)))
            self.imem_table.setItem(i, 1, QTableWidgetItem(f"{val:04X}"))

        dmem = self.cpu.dmem.data[:32]
        for i, val in enumerate(dmem):
            self.dmem_table.setItem(i, 0, QTableWidgetItem(str(i)))
            self.dmem_table.setItem(i, 1, QTableWidgetItem(f"{val:04X}"))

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


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = CPUSimulatorGUI()
    window.show()
    sys.exit(app.exec_())
