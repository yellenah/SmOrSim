from typing import Any, Callable, Dict, Optional

from cpu.alu import ALU
from cpu.memory import DataMemory, InstructionMemory
from cpu.registers import RegisterFile
from cpu.signals import blank_signals
from isa import (
    BRANCH_OPS,
    ISA_BY_OPCODE,
    INSTR_BY_MNEMONIC,
    WORD_MASK,
    sign_extend_6,
)
from isa_loader import get_isa_config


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
        self._z_flag = False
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
        self.signals["ALU_Z"] = self._z_flag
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

        instr_def = INSTR_BY_MNEMONIC.get(mnem)
        if not instr_def:
            return

        pattern = self._get_signal_pattern(instr_def.behavior)
        if not pattern:
            return

        action = pattern.get("action", "")
        self._exec_action(action, mnem)
        self._apply_pattern_signals(pattern, "exec_signals")
        self._apply_pattern_visual(pattern, "exec_visual")

    def _exec_action(self, action: str, mnem: str) -> None:
        """Execute the computation for the EXEC phase based on action type."""
        if action == "alu_two_reg":
            a, b = self._read_reg(self.rs), self._read_reg(self.rt)
            self.A = self.alu.execute(mnem, a, b)
            self._z_flag = (self.A == 0)
            self.signals["ALUop"] = mnem
        elif action == "alu_one_reg":
            a = self._read_reg(self.rs)
            self.A = self.alu.execute(mnem, a, 0)
            self._z_flag = (self.A == 0)
            self.signals["ALUop"] = mnem
        elif action == "halt_cpu":
            self.running = False
            self.signals["decoder_signal"] = None

    def _phase_write(self) -> None:
        mnem = self._mnemonic()

        instr_def = INSTR_BY_MNEMONIC.get(mnem)
        pattern = self._get_signal_pattern(instr_def.behavior if instr_def else None)
        action = pattern.get("action", "") if pattern else ""

        if action != "branch_cond" and action != "jump_abs":
            self.PC = (self.PC + 1) & WORD_MASK

        self._apply_write_common_signals(mnem)

        if mnem != "???":
            self._set_decoder(mnem)
            self._vis(f"DEC_{mnem}")

        if pattern:
            self._write_action(action, mnem)
            self._apply_pattern_signals(pattern, "write_signals")
            self._apply_pattern_visual(pattern, "write_visual")

    def _write_action(self, action: str, mnem: str) -> None:
        """Execute the computation for the WRITE phase based on action type."""
        if action == "alu_two_reg":
            self._write_reg(self.rd, self.A)
        elif action == "alu_one_reg":
            self._write_reg(self.rd, self.A)
        elif action == "mem_store":
            base = self._read_reg(self.rs)
            addr = (base + (self.imm6 or 0)) & WORD_MASK
            val = self._read_reg(self.rt)
            self.dmem.write(addr, val)
            self.signals["mem_access"] = ("W", addr, val)
        elif action == "mem_load":
            base = self.regs.read(self.rs)
            addr = (base + (self.imm6 or 0)) & WORD_MASK
            val = self.dmem.read(addr)
            self.regs.write(self.rt, val)
            self.signals["mem_access"] = ("READ", addr, val)
            self.signals["write"] = (f"R{self.rt}", val)
            self.signals["BUS_MEMout_val"] = val
        elif action == "jump_abs":
            self.PC = (self.addr12 or 0) & WORD_MASK
        elif action == "branch_cond":
            a, b = self._read_reg(self.rs), self._read_reg(self.rt)
            take = self._evaluate_branch_condition(mnem, a, b)
            if take:
                self.PC = (self.PC + (self.imm6 or 0) + 1) & WORD_MASK
                self.signals["ldPC"] = True
            else:
                self.PC = (self.PC + 1) & WORD_MASK
            self.signals["ALUop"] = "CMP"

    def _get_signal_pattern(self, behavior: Optional[str]) -> Optional[dict]:
        """Look up the signal pattern for a given behavior type."""
        if not behavior:
            return None
        cfg = get_isa_config()
        return cfg.signal_patterns.get(behavior)

    def _apply_pattern_signals(self, pattern: dict, key: str) -> None:
        """Apply signal activations from a pattern (exec_signals or write_signals)."""
        signals_dict = pattern.get(key, {})
        if not signals_dict:
            return
        resolved = {}
        for sig_name, val in signals_dict.items():
            resolved_name = self._resolve_template(sig_name)
            resolved[resolved_name] = val
        self.signals.update(resolved)

    def _apply_pattern_visual(self, pattern: dict, key: str) -> None:
        """Apply visual path activations from a pattern."""
        visual_list = pattern.get(key, [])
        for name in visual_list:
            resolved = self._resolve_template(name)
            self._vis(resolved)

    def _resolve_template(self, template: str) -> str:
        """Replace {rs}, {rt}, {rd}, {mnem} with actual runtime values."""
        return (
            template
            .replace("{rs}", str(self.rs))
            .replace("{rt}", str(self.rt))
            .replace("{rd}", str(self.rd))
            .replace("{mnem}", self._mnemonic())
        )

    @staticmethod
    def _evaluate_branch_condition(mnem: str, a: int, b: int) -> bool:
        """Evaluate a branch condition using the ISA config."""
        instr_def = INSTR_BY_MNEMONIC.get(mnem)
        if instr_def and instr_def.condition:
            cfg = get_isa_config()
            expr = cfg.branch_conditions.get(instr_def.condition)
            if expr:
                return bool(eval(expr))
        return False
