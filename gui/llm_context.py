"""Gathers simulator context (program, CPU state, errors) for LLM prompts."""

from typing import Optional

from cpu.core import CPU
from isa_loader import get_isa_config


class LLMContextGatherer:
    """Assembles dynamic context from the simulator to inject into LLM prompts."""

    def __init__(self, cpu: CPU):
        self._cpu = cpu
        self._program_source: Optional[str] = None
        self._last_error: Optional[str] = None

    def set_program_source(self, source: str) -> None:
        self._program_source = source

    def set_last_error(self, error: Optional[str]) -> None:
        self._last_error = error

    def build_context(
        self, include_program: bool = True, include_cpu_state: bool = True
    ) -> str:
        """Build a context block to append to user messages."""
        parts = []

        if include_program and self._program_source:
            parts.append(self._format_program())

        if include_cpu_state:
            parts.append(self._format_cpu_state())

        if self._last_error:
            parts.append(f"[ASSEMBLER ERROR]\n{self._last_error}\n[/ASSEMBLER ERROR]")

        if not parts:
            return ""

        return "\n\n".join(parts)

    def _format_program(self) -> str:
        lines = self._program_source.strip().splitlines()
        numbered = "\n".join(f"  {i+1}: {line}" for i, line in enumerate(lines))
        return f"[PROGRAM]\n{numbered}\n[/PROGRAM]"

    def _format_cpu_state(self) -> str:
        cu = self._cpu.cu
        regs = self._cpu.registers.regs

        reg_str = " ".join(f"R{i}={v:04X}" for i, v in enumerate(regs))

        phase_str = cu.phase if cu.phase else "—"
        running_str = "running" if cu.running else "HALTED"

        lines = [
            "[CPU STATE]",
            f"  PC={cu.PC:04X}  IR={cu.IR:04X}  Phase={phase_str}  Cycle={cu.cycle}  Status={running_str}",
            f"  Registers: {reg_str}",
        ]

        active_signals = [
            k for k, v in cu.signals.items()
            if v is True and not k.startswith("visual_")
        ]
        if active_signals:
            lines.append(f"  Active signals: {', '.join(active_signals[:15])}")

        dmem_nonzero = [
            (i, v) for i, v in enumerate(self._cpu.dmem.data[:32]) if v != 0
        ]
        if dmem_nonzero:
            mem_str = " ".join(f"[{a}]={v:04X}" for a, v in dmem_nonzero[:10])
            lines.append(f"  DMEM (non-zero): {mem_str}")

        lines.append("[/CPU STATE]")
        return "\n".join(lines)

    @staticmethod
    def build_isa_summary() -> str:
        """Generate a dynamic ISA summary from the current config (for LLM context)."""
        cfg = get_isa_config()
        lines = [f"[ISA: {cfg.name}]"]
        lines.append(f"  {cfg.word_size}-bit, {cfg.num_registers} registers, {cfg.memory_size}-word memory")
        lines.append(f"  Instructions ({len(cfg.instructions)} total):")
        for instr in cfg.instructions:
            lines.append(f"    {instr.mnemonic} (0x{instr.opcode:X}, {instr.fmt.value}): {instr.description}")
        lines.append("[/ISA]")
        return "\n".join(lines)
