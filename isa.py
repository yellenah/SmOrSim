"""Single authoritative definition of the SmOrSim 16-bit ISA."""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Set


WORD_MASK = 0xFFFF
MEM_SIZE = 256
NUM_REGISTERS = 8
IMM6_MIN = -32
IMM6_MAX = 31
JUMP_ADDR_MAX = 0xFFF


class InstrFormat(Enum):
    R3 = "R3"
    R2 = "R2"
    MEM = "MEM"
    BR = "BR"
    J = "J"
    HALT = "HALT"


@dataclass(frozen=True)
class InstrDef:
    mnemonic: str
    opcode: int
    arity: int
    fmt: InstrFormat


INSTRUCTIONS: List[InstrDef] = [
    InstrDef("ADD", 0x0, 3, InstrFormat.R3),
    InstrDef("SUB", 0x1, 3, InstrFormat.R3),
    InstrDef("AND", 0x2, 3, InstrFormat.R3),
    InstrDef("OR", 0x3, 3, InstrFormat.R3),
    InstrDef("XOR", 0x4, 3, InstrFormat.R3),
    InstrDef("SLL", 0x5, 3, InstrFormat.R3),
    InstrDef("LD", 0x6, 2, InstrFormat.MEM),
    InstrDef("ST", 0x7, 2, InstrFormat.MEM),
    InstrDef("BEQ", 0x8, 3, InstrFormat.BR),
    InstrDef("BNEQ", 0x9, 3, InstrFormat.BR),
    InstrDef("BLT", 0xA, 3, InstrFormat.BR),
    InstrDef("BEGT", 0xB, 3, InstrFormat.BR),
    InstrDef("J", 0xC, 1, InstrFormat.J),
    InstrDef("MOV", 0xD, 2, InstrFormat.R2),
    InstrDef("NOT", 0xE, 2, InstrFormat.R2),
    InstrDef("HALT", 0xF, 0, InstrFormat.HALT),
]

OPCODES: Dict[str, int] = {d.mnemonic: d.opcode for d in INSTRUCTIONS}
ISA: Dict[str, int] = {d.mnemonic: d.arity for d in INSTRUCTIONS}
ISA_BY_OPCODE: Dict[int, str] = {d.opcode: d.mnemonic for d in INSTRUCTIONS}
INSTR_BY_MNEMONIC: Dict[str, InstrDef] = {d.mnemonic: d for d in INSTRUCTIONS}

R3_OPS: Set[str] = {d.mnemonic for d in INSTRUCTIONS if d.fmt == InstrFormat.R3}
R2_OPS: Set[str] = {d.mnemonic for d in INSTRUCTIONS if d.fmt == InstrFormat.R2}
MEM_OPS: Set[str] = {d.mnemonic for d in INSTRUCTIONS if d.fmt == InstrFormat.MEM}
BR_OPS: Set[str] = {d.mnemonic for d in INSTRUCTIONS if d.fmt == InstrFormat.BR}
ALU_R_OPS: Set[str] = R3_OPS | {"MOV", "NOT"}
WRITE_ALU_OPS: Set[str] = R3_OPS | {"MOV", "NOT"}
BRANCH_OPS: Set[str] = BR_OPS | {"J"}
MNEMONICS: List[str] = [d.mnemonic for d in INSTRUCTIONS]


def sign_extend_6(value: int) -> int:
    """Sign-extend a 6-bit two's-complement value."""
    value &= 0x3F
    return value - 0x40 if (value & 0x20) else value


def encode_imm6(value: int) -> int:
    """Validate and encode a signed immediate for a 6-bit field."""
    if value < IMM6_MIN or value > IMM6_MAX:
        raise ValueError(f"Immediate value {value} out of 6-bit range ({IMM6_MIN}..{IMM6_MAX})")
    if value < 0:
        return (1 << 6) + value
    return value
