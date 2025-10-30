from cpu.alu import ALU
from cpu.memory import InstructionMemory, DataMemory
from cpu.registers import RegisterFile

ISA_BY_OPCODE = {
    0x0: "ADD",  0x1: "SUB",  0x2: "AND",  0x3: "OR",
    0x4: "XOR",  0x5: "SLL", 0x6: "LD",   0x7: "ST",
    0x8: "BEQ",  0x9: "BNEQ", 0xA: "BLT",  0xB: "BEGT",
    0xC: "J",    0xD: "MOV",  0xE: "NOT",  0xF: "HALT",
}


def sign_extend_6(value: int) -> int:
    value &= 0x3F
    return value - 0x40 if (value & 0x20) else value


class ControlUnit:
    """
    3-phase controller (FETCH → EXEC → WRITE)
    with separate instruction and data memory.
    """

    def __init__(self, imem: InstructionMemory, dmem: DataMemory, registers: RegisterFile, alu: ALU):
        self.imem = imem
        self.dmem = dmem
        self.regs = registers
        self.alu = alu
        self.PC = 0
        self.IR = 0
        self.running = True
        self.cycle = 0

        self.phase = None
        self.next_phase = "FETCH"

        self.opcode = None
        self.rs = self.rt = self.rd = None
        self.imm6 = self.addr12 = None

        self.A = 0
        self.signals = self._new_blank_signals()


    def _new_blank_signals(self):
        s = {
            "cycle": self.cycle, "phase": self.phase, "PC_before": self.PC, "PC_after": self.PC, "IR": self.IR,
            "opcode": None, "decoder_signal": None, "active_units": [], "reads": [], "write": None, "mem_access": None,
            "alu": None, "visual_active": [], "DC2_in": None, "DC2_ena": None, "IR_code": None, "IR_rs1": None,
            "IR_rs2": None, "IR_rd": None, "IR_imm": None, "opcode_decoder_active": False, "reg_decoder_active": False,
            "MP1_rs1": None, "MP1_rs2": None, "ALU_op": None, "ALU_out": None, "A_ld": None, "DC1_dst": None,
            "DC1_ir": None, "T_ALUout": None, "T_MEMout": None, "ST": None, "LD": None, "bus": None, "DATAMEM_out": None,
            "REGS_out": None, "MP0_mx1": None, "MP0_out": None, "BRANCH_ADD": None,
        }

        s.update({
            "rdINS": False, "ldIR": False,
            "incPC": False, "ldPC": False,
            "rdMEM": False, "wrMEM": False,
            "EXTen": False, "ADDen": False,
            "mx1": None, "mx2": None,
            "ALUop": None, "halt": False,
        })

        s.update({
            "PC_val": 0,
            "IR_val": 0,
            "ALU_A_val": 0,
            "ALU_B_val": 0,
            "BUS_ALUout_val": 0,
            "BUS_MEMout_val": 0,
            "MEM_val": 0,
            "DataMemA_val": 0,
            "DataMemDI_val": 0,
        })

        for i in range(8):
            s[f"ldR{i}"] = False

        for key in "ADD SUB AND OR XOR SLL LD ST BEQ BNEQ BLT BEGT J MOV NOT HALT".split():
            s[f"DEC_{key}"] = False

        for mx in ("MX_A_RS1", "MX_B_RS2", "MX_B_IMM"):
            s[mx] = False

        s["MXB_IMM_IN"] = False
        return s


    @staticmethod
    def decode(instr: int):
        opcode = (instr >> 12) & 0xF
        rs = (instr >> 9) & 0x7
        rt = (instr >> 6) & 0x7
        rd = (instr >> 3) & 0x7
        imm6 = sign_extend_6(instr & 0x3F)
        addr12 = instr & 0x0FFF
        return opcode, rs, rt, rd, imm6, addr12

    def _set_decoder(self, mnem: str):
        key = f"DEC_{mnem}"
        if key in self.signals:
            self.signals[key] = True
        self.signals["decoder_signal"] = key
        self.signals["opcode"] = mnem

    def _vis(self, *names):
        for n in names:
            if n not in self.signals["visual_active"]:
                self.signals["visual_active"].append(n)

    # ----------------------------------------------------------------------

    def clock(self):
        if not self.running:
            return self.signals

        self.cycle += 1
        self.signals = self._new_blank_signals()
        self.phase = self.next_phase
        self.signals["phase"] = self.phase
        self.signals["cycle"] = self.cycle
        self.signals["PC_before"] = self.PC
        self.signals["IR"] = self.IR

        if self.phase == "FETCH":
            self._phase_fetch()
            self.next_phase = "EXEC"
        elif self.phase == "EXEC":
            self._phase_exec()
            self.next_phase = "WRITE"
        elif self.phase == "WRITE":
            self._phase_write()
            self.next_phase = "FETCH"

        self.signals["PC_after"] = self.PC
        return self.signals


    def _phase_fetch(self):
        self.signals["active_units"] = ["ldIR"]
        self.signals.update({
            "rdINS": True,
            "ldINS": True,
            "ldIR": True,
            "DC2_in": True,
            "DC2_ena": True,
            "REGS_out": True,
            "DC1_ir": True,
            "A_out": True,
            "MP0_out": True,
            "BRANCH_ADD": True,
            "ST": True,
            "MX_A_bus": True,
            "MX_B_bus": True,
            "ALU_aktivno": True,
        })

        self.signals["PC_val"] = self.PC
        self.signals["IR_val"] = self.IR
        self.signals["ALU_A_val"] = 0
        self.signals["ALU_B_val"] = 0
        self.signals["BUS_ALUout_val"] = 0
        self.signals["MEM_val"] = 0

        instr = self.imem.read(self.PC)
        self.IR = instr
        self.opcode, self.rs, self.rt, self.rd, self.imm6, self.addr12 = self.decode(instr)

        self.signals.update({
            "IR_code": self.opcode,
            "IR_rs1": self.rs,
            "IR_rs2": self.rt,
            "IR_rd": self.rd,
            "IR_imm": self.imm6,
            "opcode_decoder_active": True,
        })

        mnem = ISA_BY_OPCODE.get(self.opcode, "???")
        if mnem != "???":
            self._set_decoder(mnem)
            self._vis(f"DEC_{mnem}")


    def _phase_exec(self):
        self.signals["active_units"] = []
        mnem = ISA_BY_OPCODE.get(self.opcode, "???")

        self.signals.update({
            "PC_val": self.PC,
            "IR_val": self.IR,
            "ALU_A_val": self.regs.read(self.rs) if self.rs is not None else 0,
            "ALU_B_val": self.regs.read(self.rt) if self.rt is not None else 0,
            "BUS_ALUout_val": self.A,
            "MEM_val": 0,
            "ALU_aktivno": True,
        })

        def r(i):
            val = self.regs.read(i)
            self.signals["reads"].append(f"R{i}")
            return val

        self.signals.update({
            "alu": None,
            "mem_access": None,
            "REGS_out": True,
            "IR_code": self.opcode,
            "DC2_in": True,
            "DC2_ena": True,
            "DC1_ir": True,
            "A_out": True,
            "MP0_out": True,
            "rdINS": True,
            "BRANCH_ADD": True,
            "ST": True,
            "MX_A_bus": True,
            "MX_B_bus": True,
        })

        if mnem != "???":
            self._set_decoder(mnem)
            self._vis(f"DEC_{mnem}")

        if mnem in ("ADD", "SUB", "AND", "OR", "XOR", "SLL"):
            self.signals["active_units"] = ["rs1", "rs2", "ldA"]
            a, b = r(self.rs), r(self.rt)
            self.A = self.alu.execute(mnem, a, b)
            print(self.A)
            self.signals.update({
                "MX_A_RS1": True,
                "MX_A_bus": True,
                "MX_B_RS2": True,
                "MX_B_bus": True,
                "ALUop": mnem,
                "ALU_op": True,
                "A_ld": True
            })
            self._vis("MX_A_RS1", "MX_B_RS2", "ALU_PATH")

        elif mnem == "LD": return

        elif mnem == "ST": return

        elif mnem == "MOV":
            self.signals["active_units"] = ["rs1", "ldA"]
            a = r(self.rs)
            self.A = a
            self.signals.update({
                "MX_A_RS1": True,
                "MX_A_bus": True,
                "ALUop": "MOV",
                "ALU_op": True,
                "A_ld": True
            })
            self._set_decoder("MOV")
            self._vis("DEC_MOV", "MX_A_RS1", "ALU_PATH")

        elif mnem == "NOT":
            self.signals["active_units"] = ["rs1", "ldA"]
            a = r(self.rs)
            self.A = self.alu.execute("NOT", a, 0)
            self.signals.update({
                "MX_A_RS1": True,
                "MX_A_bus": True,
                "ALUop": "NOT",
                "ALU_op": True,
                "A_ld": True
            })
            self._set_decoder("NOT")
            self._vis("DEC_NOT", "MX_A_RS1", "ALU_PATH")

        elif mnem == "HALT":
            print("HALT")
            self.running = False
            self.signals["halt"] = True
            self.signals["decoder_signal"] = None



    def _phase_write(self):
        mnem = ISA_BY_OPCODE.get(self.opcode, "???")

        self.PC = (self.PC + 1) & 0xFFFF if mnem not in ("J", "BEQ", "BNEQ", "BLT", "BEGT") else self.PC

        self.signals.update({
            "A_ld": False,
            "incPC": mnem not in ("J", "BEQ", "BNEQ", "BLT", "BEGT"),
            "DC1_dst": mnem not in ("J", "BEQ", "BNEQ"),
            "DC1_ir": True,
            "REGS_out": True,
            "IR_code": self.opcode,
            "DC2_in": True,
            "DC2_ena": True,
            "A_out": True,
            "rdINS": True,
            "MP0_out": True,
            "BRANCH_ADD": True,
            "ST": True,
            "MX_A_bus": True,
            "MX_B_bus": True,
            "ALU_aktivno": True,
            "PC_val": self.PC,
            "IR_val": self.IR,
            "ALU_A_val": self.regs.read(self.rs) if self.rs is not None else 0,
            "ALU_B_val": self.regs.read(self.rt) if self.rt is not None else 0,
            "BUS_ALUout_val": self.A,
        })

        if hasattr(self, "last_mem_addr"):
            self.signals["DataMemA_val"] = self.last_mem_addr
        else:
            self.signals["DataMemA_val"] = 0

        if hasattr(self, "last_mem_data"):
            self.signals["DataMemDI_val"] = self.last_mem_data
        else:
            self.signals["DataMemDI_val"] = 0

        try:
            self.signals["MEM_val"] = self.dmem.data[self.PC]
        except Exception:
            self.signals["MEM_val"] = 0

        if mnem != "???":
            self._set_decoder(mnem)
            self._vis(f"DEC_{mnem}")

        def r(i):
            val = self.regs.read(i)
            self.signals["reads"].append(f"R{i}")
            return val

        def w(i, val):
            self.regs.write(i, val)
            self.signals["write"] = f"R{i}"
            self.signals[f"ldR{i}"] = True
            self._vis(f"WRITE_R{i}")

        if mnem in ("ADD", "SUB", "AND", "OR", "XOR", "SLL", "MOV", "NOT"):
            self.signals["active_units"] = ["ALUout", "dst", f"ldR{self.rd}"]
            self.signals.update({
                "ALU_out": True,
                "bus": True,
                "T_ALUout": True,
            })

            w(self.rd, self.A)

        if mnem == "ST":
            self.signals["active_units"] = ["rs1", "rs2", "inc"]
            self.signals["DC1_dst"] = False
            base = r(self.rd)
            addr = (base + self.imm6) & 0xFFFF
            val = r(self.rs)
            self.dmem.write(addr, val)
            self.signals.update({
                "MX_A_RS1": True, "MX_B_IMM": True,
                "MX_A_bus": True,
                "ALU_op": True,
                "MXB_IMM_IN": True,
                "wrMEM": True, "ST": True,
            })

            self.PC = (self.PC + 1) & 0xFFFF

            self.signals.update({
                "MX_A_RS1": True,
                "MX_A_bus": True,
                "MX_B_RS2": True,
                "MX_B_bus": True,
                "ALU_op": True,
            })
            self._vis("MX_A_RS1", "MX_B_RS2")

            self.signals["mem_access"] = ("W", addr, val)


        elif mnem == "LD":
            # R[rs] + sign_extend(imm6)
            self.signals["active_units"] = ["rs1", f"R{self.rt}", "dst", "MEMout", "inc"]
            base = self.regs.read(self.rs)
            off = sign_extend_6(self.imm6)
            addr = (base + off) & 0xFFFF
            val = self.dmem.read(addr)
            print(self.rt)
            self.regs.write(self.rt, val)
            self.signals["incPC"] = True
            self.signals["rdMEM"] = True
            self.signals["mem_access"] = ("READ", addr, val)
            self.signals["write"] = (f"R{self.rt}", val)

            self.signals.update({
                "MX_A_RS1": True,
                "MX_A_bus": True,
                "MX_B_IMM": True,
                "EXTen": True,
                "ALU_op": True,
                "LD": True,
                "T_MEMout": True,
                "DATAMEM_out": True,
                "bus": True,
                "BUS_MEMout_val": val,
            })
            self._set_decoder("LD")
            self._vis("LD", "MX_A_RS1", "MX_B_IMM", "T_MEMout", f"ldR{self.rt}")
            return

        elif mnem == "J":
            self.signals["active_units"] = ["mx1", "ld"]
            self.PC = self.addr12 & 0xFFFF
            self.signals.update({"ldPC": True, "mx1": "jump"})
            self.signals.update({"MP0_mx1": True})
            self._set_decoder("J")
            self._vis("DEC_J")

        elif mnem in ("BEQ", "BNEQ", "BLT", "BEGT"):
            self.signals["active_units"] = ["rs1", "rs2", "ldA", "ld"]
            a, b = r(self.rs), r(self.rt)
            take = (
                (mnem == "BEQ" and a == b)
                or (mnem == "BNEQ" and a != b)
                or (mnem == "BLT" and a < b)
                or (mnem == "BEGT" and a >= b)
            )
            if take:
                self.PC = (self.PC + self.imm6 + 1) & 0xFFFF
                self.signals["ldPC"] = True
            else:
                self.PC = (self.PC + 1) & 0xFFFF
            self.signals["ALUop"] = "CMP"
            self._vis(f"DEC_{mnem}", "ALU_PATH")
            self.signals.update({
                "MX_A_RS1": True,
                "MX_A_bus": True,
                "MX_B_RS2": True,
                "MX_B_bus": True,
                "ALU_op": True,
                "A_ld": True
            })
