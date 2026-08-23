"""
Single authoritative definition of the SmOrSim 16-bit ISA.

This module now loads its configuration from isa_config.yaml via isa_loader.
All public names remain backward-compatible — existing imports still work.
"""

from typing import Dict, List, Set

from isa_loader import InstrDef, InstrFormat, get_isa_config

# Load the ISA configuration
_cfg = get_isa_config()

# Architecture constants
WORD_MASK: int = _cfg.word_mask
MEM_SIZE: int = _cfg.memory_size
NUM_REGISTERS: int = _cfg.num_registers
IMM6_MIN: int = _cfg.imm6_min
IMM6_MAX: int = _cfg.imm6_max
JUMP_ADDR_MAX: int = _cfg.jump_addr_max

# Re-export InstrFormat and InstrDef for backward compatibility
InstrFormat = InstrFormat
InstrDef = InstrDef

# Instruction list and derived lookups
INSTRUCTIONS: List[InstrDef] = _cfg.instructions
OPCODES: Dict[str, int] = _cfg._opcodes
ISA: Dict[str, int] = _cfg._isa
ISA_BY_OPCODE: Dict[int, str] = _cfg._isa_by_opcode
INSTR_BY_MNEMONIC: Dict[str, InstrDef] = _cfg._instr_by_mnemonic

# Format-based instruction sets
R3_OPS: Set[str] = _cfg._r3_ops
R2_OPS: Set[str] = _cfg._r2_ops
MEM_OPS: Set[str] = _cfg._mem_ops
BR_OPS: Set[str] = _cfg._br_ops
ALU_R_OPS: Set[str] = _cfg._alu_r_ops
WRITE_ALU_OPS: Set[str] = _cfg._write_alu_ops
BRANCH_OPS: Set[str] = _cfg._branch_ops
HALT_OPS: Set[str] = _cfg._halt_ops
MNEMONICS: List[str] = _cfg._mnemonics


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
