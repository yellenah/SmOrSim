"""
Loads ISA configuration from YAML and exposes a structured ISA definition.

This module reads isa_config.yaml and provides the same data structures
that the rest of the codebase expects (INSTRUCTIONS, OPCODES, ISA, etc.),
enabling the instruction set to be modified without changing code.
"""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

import yaml


_DEFAULT_CONFIG_PATH = Path(__file__).parent / "isa_config.yaml"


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
    alu_op: Optional[str] = None
    behavior: Optional[str] = None
    condition: Optional[str] = None
    description: str = ""


@dataclass
class ISAConfig:
    """Complete ISA configuration loaded from YAML."""

    name: str = "SmOrSim-16"
    word_size: int = 16
    num_registers: int = 8
    memory_size: int = 256
    imm6_min: int = -32
    imm6_max: int = 31
    jump_addr_bits: int = 12

    instructions: List[InstrDef] = field(default_factory=list)
    alu_operations: Dict[str, str] = field(default_factory=dict)
    branch_conditions: Dict[str, str] = field(default_factory=dict)
    formats: Dict[str, dict] = field(default_factory=dict)
    signal_patterns: Dict[str, dict] = field(default_factory=dict)

    # Derived lookup tables (populated by _build_lookups)
    _opcodes: Dict[str, int] = field(default_factory=dict, repr=False)
    _isa: Dict[str, int] = field(default_factory=dict, repr=False)
    _isa_by_opcode: Dict[int, str] = field(default_factory=dict, repr=False)
    _instr_by_mnemonic: Dict[str, InstrDef] = field(default_factory=dict, repr=False)
    _r3_ops: Set[str] = field(default_factory=set, repr=False)
    _r2_ops: Set[str] = field(default_factory=set, repr=False)
    _mem_ops: Set[str] = field(default_factory=set, repr=False)
    _br_ops: Set[str] = field(default_factory=set, repr=False)
    _alu_r_ops: Set[str] = field(default_factory=set, repr=False)
    _write_alu_ops: Set[str] = field(default_factory=set, repr=False)
    _branch_ops: Set[str] = field(default_factory=set, repr=False)
    _halt_ops: Set[str] = field(default_factory=set, repr=False)
    _mnemonics: List[str] = field(default_factory=list, repr=False)

    def _build_lookups(self) -> None:
        """Populate derived lookup tables from the instruction list."""
        self._opcodes = {d.mnemonic: d.opcode for d in self.instructions}
        self._isa = {d.mnemonic: d.arity for d in self.instructions}
        self._isa_by_opcode = {d.opcode: d.mnemonic for d in self.instructions}
        self._instr_by_mnemonic = {d.mnemonic: d for d in self.instructions}
        self._r3_ops = {d.mnemonic for d in self.instructions if d.fmt == InstrFormat.R3}
        self._r2_ops = {d.mnemonic for d in self.instructions if d.fmt == InstrFormat.R2}
        self._mem_ops = {d.mnemonic for d in self.instructions if d.fmt == InstrFormat.MEM}
        self._br_ops = {d.mnemonic for d in self.instructions if d.fmt == InstrFormat.BR}
        self._alu_r_ops = self._r3_ops | {
            d.mnemonic for d in self.instructions
            if d.fmt == InstrFormat.R2 and d.alu_op is not None
        }
        self._write_alu_ops = self._alu_r_ops.copy()
        self._branch_ops = self._br_ops | {
            d.mnemonic for d in self.instructions if d.fmt == InstrFormat.J
        }
        self._halt_ops = {d.mnemonic for d in self.instructions if d.fmt == InstrFormat.HALT}
        self._mnemonics = [d.mnemonic for d in self.instructions]

    @property
    def jump_addr_max(self) -> int:
        return (1 << self.jump_addr_bits) - 1

    @property
    def word_mask(self) -> int:
        return (1 << self.word_size) - 1


def load_isa_config(config_path: Optional[Path] = None) -> ISAConfig:
    """Load ISA from a YAML config file."""
    path = config_path or _DEFAULT_CONFIG_PATH
    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    arch = raw.get("architecture", {})
    config = ISAConfig(
        name=arch.get("name", "SmOrSim-16"),
        word_size=arch.get("word_size", 16),
        num_registers=arch.get("num_registers", 8),
        memory_size=arch.get("memory_size", 256),
        imm6_min=arch.get("imm6_min", -32),
        imm6_max=arch.get("imm6_max", 31),
        jump_addr_bits=arch.get("jump_addr_bits", 12),
    )

    config.formats = raw.get("formats", {})
    config.alu_operations = raw.get("alu_operations", {})
    config.branch_conditions = raw.get("branch_conditions", {})
    config.signal_patterns = raw.get("signal_patterns", {})

    max_opcodes = 1 << arch.get("opcode_bits", 4)

    for entry in raw.get("instructions", []):
        opcode = entry["opcode"]
        if isinstance(opcode, str):
            opcode = int(opcode, 16)
        fmt_str = entry["format"]
        fmt = InstrFormat(fmt_str)
        arity = config.formats.get(fmt_str, {}).get("arity", 0)

        instr = InstrDef(
            mnemonic=entry["mnemonic"],
            opcode=opcode,
            arity=arity,
            fmt=fmt,
            alu_op=entry.get("alu_op"),
            behavior=entry.get("behavior"),
            condition=entry.get("condition"),
            description=entry.get("description", ""),
        )
        config.instructions.append(instr)

    if len(config.instructions) > max_opcodes:
        raise ValueError(
            f"Too many instructions ({len(config.instructions)}). "
            f"The {arch.get('opcode_bits', 4)}-bit opcode field supports at most {max_opcodes}."
        )

    seen_opcodes: Dict[int, str] = {}
    for instr in config.instructions:
        if instr.opcode in seen_opcodes:
            raise ValueError(
                f"Duplicate opcode 0x{instr.opcode:X}: "
                f"'{instr.mnemonic}' conflicts with '{seen_opcodes[instr.opcode]}'."
            )
        if instr.opcode >= max_opcodes:
            raise ValueError(
                f"Opcode 0x{instr.opcode:X} for '{instr.mnemonic}' exceeds "
                f"maximum value 0x{max_opcodes - 1:X} ({arch.get('opcode_bits', 4)}-bit field)."
            )
        seen_opcodes[instr.opcode] = instr.mnemonic

    config._build_lookups()
    return config


# Module-level singleton: loaded once at import time
_config: Optional[ISAConfig] = None


def get_isa_config() -> ISAConfig:
    """Get the global ISA configuration (lazy-loaded singleton)."""
    global _config
    if _config is None:
        _config = load_isa_config()
    return _config


def reload_isa_config(config_path: Optional[Path] = None) -> ISAConfig:
    """Reload ISA from file (for dynamic reconfiguration)."""
    global _config
    _config = load_isa_config(config_path)
    return _config
