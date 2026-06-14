"""Default signal schema for the control unit and GUI visualizer."""

from typing import Any, Dict, List

from isa import MNEMONICS, NUM_REGISTERS


def blank_signals(cycle: int = 0, phase=None, pc: int = 0, ir: int = 0) -> Dict[str, Any]:
    """Return a fresh signal dict with all keys initialized to defaults."""
    s: Dict[str, Any] = {
        "cycle": cycle,
        "phase": phase,
        "PC_before": pc,
        "PC_after": pc,
        "IR": ir,
        "opcode": None,
        "decoder_signal": None,
        "active_units": [],
        "reads": [],
        "write": None,
        "mem_access": None,
        "alu": None,
        "visual_active": [],
        "DC2_in": None,
        "DC2_ena": None,
        "IR_code": None,
        "IR_rs1": None,
        "IR_rs2": None,
        "IR_rd": None,
        "IR_imm": None,
        "opcode_decoder_active": False,
        "reg_decoder_active": False,
        "MP1_rs1": None,
        "MP1_rs2": None,
        "ALU_op": None,
        "ALU_Z": False,
        "ALU_out": None,
        "A_ld": None,
        "DC1_dst": None,
        "DC1_ir": None,
        "T_ALUout": None,
        "T_MEMout": None,
        "ST": None,
        "LD": None,
        "bus": None,
        "DATAMEM_out": None,
        "REGS_out": None,
        "MP0_mx1": None,
        "MP0_out": None,
        "BRANCH_ADD": None,
        "rdINS": False,
        "ldIR": False,
        "incPC": False,
        "ldPC": False,
        "rdMEM": False,
        "wrMEM": False,
        "EXTen": False,
        "ADDen": False,
        "mx1": None,
        "mx2": None,
        "ALUop": None,
        "halt": False,
        "PC_val": 0,
        "IR_val": 0,
        "ALU_A_val": 0,
        "ALU_B_val": 0,
        "BUS_ALUout_val": 0,
        "BUS_MEMout_val": 0,
        "MEM_val": 0,
        "DataMemA_val": 0,
        "DataMemDI_val": 0,
    }

    for i in range(NUM_REGISTERS):
        s[f"ldR{i}"] = False

    for mnem in MNEMONICS:
        s[f"DEC_{mnem}"] = False

    for mx in ("MX_A_RS1", "MX_B_RS2", "MX_B_IMM"):
        s[mx] = False

    s["MXB_IMM_IN"] = False
    return s
