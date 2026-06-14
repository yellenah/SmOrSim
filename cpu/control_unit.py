from typing import Any, Dict, Optional

from cpu.alu import ALU
from cpu.memory import DataMemory, InstructionMemory
from cpu.registers import RegisterFile
from cpu.signals import blank_signals
from isa import (
    ALU_R_OPS,
    BR_OPS,
    BRANCH_OPS,
    ISA_BY_OPCODE,
    WORD_MASK,
    WRITE_ALU_OPS,
    sign_extend_6,
)


class ControlUnit:
    """3-phase controller (FETCH → EXEC → WRITE) with separate instruction and data memory."""

    def __init__(
        self,
        imem: InstructionMemory,
        dmem: DataMemory,
        registers: RegisterFile,
        alu: ALU,
    ):
        self.imem = imem
        self.dmem = dmem
        self.regs = registers
        self.alu = alu
        self.PC = 0
        self.IR = 0
        self.running = True
        self.cycle = 0

        self.phase: Optional[str] = None
        self.next_phase = "FETCH"

        self.opcode: Optional[int] = None
        self.rs: Optional[int] = None
        self.rt: Optional[int] = None
        self.rd: Optional[int] = None
        self.imm6: Optional[int] = None
        self.addr12: Optional[int] = None

        self.A = 0
        self.signals: Dict[str, Any] = self._new_blank_signals()

    def _new_blank_signals(self) -> Dict[str, Any]:
        return blank_signals(self.cycle, self.phase, self.PC, self.IR)

    @staticmethod
    def decode(instr: int):
        opcode = (instr >> 12) & 0xF
        rs = (instr >> 9) & 0x7
        rt = (instr >> 6) & 0x7
        rd = (instr >> 3) & 0x7
        imm6 = sign_extend_6(instr & 0x3F)
        addr12 = instr & 0x0FFF
        return opcode, rs, rt, rd, imm6, addr12

    def _set_decoder(self, mnem: str) -> None:
        key = f"DEC_{mnem}"
        if key in self.signals:
            self.signals[key] = True
        self.signals["decoder_signal"] = key
        self.signals["opcode"] = mnem

    def _vis(self, *names: str) -> None:
        for n in names:
            if n not in self.signals["visual_active"]:
                self.signals["visual_active"].append(n)

    def _read_reg(self, idx: int) -> int:
        val = self.regs.read(idx)
        self.signals["reads"].append(f"R{idx}")
        return val

    def _write_reg(self, idx: int, val: int) -> None:
        self.regs.write(idx, val)
        self.signals["write"] = f"R{idx}"
        self.signals[f"ldR{idx}"] = True
        self._vis(f"WRITE_R{idx}")

    def _mnemonic(self) -> str:
        return ISA_BY_OPCODE.get(self.opcode, "???")

    def _apply_exec_common_signals(self) -> None:
        self.signals.update({
            "PC_val": self.PC,
            "IR_val": self.IR,
            "ALU_A_val": self.regs.read(self.rs) if self.rs is not None else 0,
            "ALU_B_val": self.regs.read(self.rt) if self.rt is not None else 0,
            "BUS_ALUout_val": self.A,
            "MEM_val": 0,
            "ALU_aktivno": True,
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

    def _apply_write_common_signals(self, mnem: str) -> None:
        self.signals.update({
            "A_ld": False,
            "incPC": mnem not in BRANCH_OPS,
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
            "DataMemA_val": getattr(self, "last_mem_addr", 0),
            "DataMemDI_val": getattr(self, "last_mem_data", 0),
            "MEM_val": self.dmem.data[self.PC % self.dmem.size],
        })

    def clock(self) -> Dict[str, Any]:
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
        if self.signals.get("ALU_aktivno"):
            self.signals["ALU_Z"] = self.A == 0
        return self.signals

    def get_overlay_values(self) -> Dict[str, int]:
        """Return hex overlay values for the schematic GUI."""
        sig = self.signals
        if sig.get("T_ALUout"):
            bus = self.A
        elif sig.get("T_MEMout"):
            bus = sig.get("BUS_MEMout_val", 0)
        else:
            bus = 0

        if sig.get("MX_B_RS2") and self.rt is not None:
            mem_a = (self.regs.peek(self.rt) + (self.imm6 or 0)) & WORD_MASK
        else:
            mem_a = (self.regs.peek(0) + (self.imm6 or 0)) & WORD_MASK

        if sig.get("MX_A_RS1") and self.rs is not None:
            mem_di = self.regs.peek(self.rs)
        else:
            mem_di = self.regs.peek(0)

        alu_a = self.regs.peek(self.rs) if sig.get("MX_A_RS1") and self.rs is not None else self.regs.peek(0)
        alu_b = self.regs.peek(self.rt) if sig.get("MX_B_RS2") and self.rt is not None else self.regs.peek(0)

        return {
            "PC": self.PC,
            "IR": self.IR,
            "ADD1out": (self.PC + (self.imm6 or 0)) & WORD_MASK,
            "A": self.A,
            "ALU_A": alu_a,
            "ALU_B": alu_b,
            "DataMemA": mem_a,
            "DataMemDI": mem_di,
            "BUS_ALUout": bus,
            "BUS_MEMout": bus,
        }

    def _phase_fetch(self) -> None:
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
            "PC_val": self.PC,
            "IR_val": self.IR,
            "ALU_A_val": 0,
            "ALU_B_val": 0,
            "BUS_ALUout_val": 0,
            "MEM_val": 0,
        })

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

        mnem = self._mnemonic()
        if mnem != "???":
            self._set_decoder(mnem)
            self._vis(f"DEC_{mnem}")

    def _phase_exec(self) -> None:
        self.signals["active_units"] = []
        mnem = self._mnemonic()
        self._apply_exec_common_signals()

        if mnem != "???":
            self._set_decoder(mnem)
            self._vis(f"DEC_{mnem}")

        handler = {
            **{m: self._exec_alu_r for m in ALU_R_OPS if m not in ("MOV", "NOT")},
            "MOV": self._exec_mov,
            "NOT": self._exec_not,
            "HALT": self._exec_halt,
        }.get(mnem)

        if handler:
            handler(mnem)

    def _exec_alu_r(self, mnem: str) -> None:
        self.signals["active_units"] = ["rs1", "rs2", "ldA"]
        a, b = self._read_reg(self.rs), self._read_reg(self.rt)
        self.A = self.alu.execute(mnem, a, b)
        self.signals.update({
            "MX_A_RS1": True,
            "MX_A_bus": True,
            "MX_B_RS2": True,
            "MX_B_bus": True,
            "ALUop": mnem,
            "ALU_op": True,
            "A_ld": True,
        })
        self._vis("MX_A_RS1", "MX_B_RS2", "ALU_PATH")

    def _exec_mov(self, _mnem: str) -> None:
        self.signals["active_units"] = ["rs1", "ldA"]
        self.A = self._read_reg(self.rs)
        self.signals.update({
            "MX_A_RS1": True,
            "MX_A_bus": True,
            "ALUop": "MOV",
            "ALU_op": True,
            "A_ld": True,
        })
        self._set_decoder("MOV")
        self._vis("DEC_MOV", "MX_A_RS1", "ALU_PATH")

    def _exec_not(self, _mnem: str) -> None:
        self.signals["active_units"] = ["rs1", "ldA"]
        a = self._read_reg(self.rs)
        self.A = self.alu.execute("NOT", a, 0)
        self.signals.update({
            "MX_A_RS1": True,
            "MX_A_bus": True,
            "ALUop": "NOT",
            "ALU_op": True,
            "A_ld": True,
        })
        self._set_decoder("NOT")
        self._vis("DEC_NOT", "MX_A_RS1", "ALU_PATH")

    def _exec_halt(self, _mnem: str = "") -> None:
        self.running = False
        self.signals["halt"] = True
        self.signals["decoder_signal"] = None

    def _phase_write(self) -> None:
        mnem = self._mnemonic()

        if mnem not in BRANCH_OPS:
            self.PC = (self.PC + 1) & WORD_MASK

        self._apply_write_common_signals(mnem)

        if mnem != "???":
            self._set_decoder(mnem)
            self._vis(f"DEC_{mnem}")

        handler = {
            **{m: self._write_alu_result for m in WRITE_ALU_OPS},
            "ST": self._write_st,
            "LD": self._write_ld,
            "J": self._write_j,
            **{m: self._write_branch for m in BR_OPS},
        }.get(mnem)

        if handler:
            handler(mnem)

    def _write_alu_result(self, _mnem: str) -> None:
        self.signals["active_units"] = ["ALUout", "dst", f"ldR{self.rd}"]
        self.signals.update({"ALU_out": True, "bus": True, "T_ALUout": True})
        self._write_reg(self.rd, self.A)

    def _write_st(self, _mnem: str) -> None:
        self.signals["active_units"] = ["rs1", "rs2", "inc"]
        self.signals["DC1_dst"] = False
        base = self._read_reg(self.rd)
        addr = (base + (self.imm6 or 0)) & WORD_MASK
        val = self._read_reg(self.rs)
        self.dmem.write(addr, val)
        self.signals.update({
            "MX_A_RS1": True,
            "MX_B_IMM": True,
            "MX_A_bus": True,
            "ALU_op": True,
            "MXB_IMM_IN": True,
            "wrMEM": True,
            "ST": True,
            "MX_B_RS2": True,
            "MX_B_bus": True,
        })
        self._vis("MX_A_RS1", "MX_B_RS2")
        self.signals["mem_access"] = ("W", addr, val)

    def _write_ld(self, _mnem: str) -> None:
        self.signals["active_units"] = ["rs1", f"R{self.rt}", "dst", "MEMout", "inc"]
        base = self.regs.read(self.rs)
        addr = (base + (self.imm6 or 0)) & WORD_MASK
        val = self.dmem.read(addr)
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

    def _write_j(self, _mnem: str) -> None:
        self.signals["active_units"] = ["mx1", "ld"]
        self.PC = (self.addr12 or 0) & WORD_MASK
        self.signals.update({"ldPC": True, "mx1": "jump", "MP0_mx1": True})
        self._set_decoder("J")
        self._vis("DEC_J")

    def _write_branch(self, mnem: str) -> None:
        self.signals["active_units"] = ["rs1", "rs2", "ldA", "ld"]
        a, b = self._read_reg(self.rs), self._read_reg(self.rt)
        take = (
            (mnem == "BEQ" and a == b)
            or (mnem == "BNEQ" and a != b)
            or (mnem == "BLT" and a < b)
            or (mnem == "BEGT" and a >= b)
        )
        if take:
            self.PC = (self.PC + (self.imm6 or 0) + 1) & WORD_MASK
            self.signals["ldPC"] = True
        else:
            self.PC = (self.PC + 1) & WORD_MASK
        self.signals["ALUop"] = "CMP"
        self._vis(f"DEC_{mnem}", "ALU_PATH")
        self.signals.update({
            "MX_A_RS1": True,
            "MX_A_bus": True,
            "MX_B_RS2": True,
            "MX_B_bus": True,
            "ALU_op": True,
            "A_ld": True,
        })
