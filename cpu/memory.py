import logging
from typing import List, Optional, Tuple

from isa import MEM_SIZE, WORD_MASK

logger = logging.getLogger(__name__)

AccessRecord = Optional[Tuple[str, int, int]]


class _BaseMemory:
    """Shared 16-bit word memory backing store."""

    def __init__(self, size_words: int = MEM_SIZE):
        self.data: List[int] = [0] * size_words
        self.size = size_words
        self.last_access: AccessRecord = None

    def read(self, addr: int) -> int:
        a = addr % self.size
        val = self.data[a]
        self.last_access = ("R", a, val)
        return val

    def write(self, addr: int, value: int) -> None:
        a = addr % self.size
        v = value & WORD_MASK
        self.data[a] = v
        self.last_access = ("W", a, v)

    def dump(self, start: int = 0, end: Optional[int] = None, prefix: str = "") -> None:
        end = self.size if end is None else min(end, self.size)
        for i in range(start, end):
            print(f"{prefix}{i:03}: 0x{self.data[i]:04X}")

    @staticmethod
    def _load_hex_words(path: str, size: int) -> List[int]:
        words: List[int] = []
        with open(path) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                if len(words) >= size:
                    raise MemoryError("Hex file too large for memory.")
                words.append(int(line, 16) & WORD_MASK)
        return words


class InstructionMemory(_BaseMemory):
    """Read-only instruction memory (INS MEM)."""

    def load_program(self, hex_filename: str) -> None:
        words = self._load_hex_words(hex_filename, self.size)
        for i, val in enumerate(words):
            self.data[i] = val
        logger.info("Loaded %d words from %s into instruction memory", len(words), hex_filename)

    def write(self, addr: int, value: int) -> None:
        raise PermissionError("Instruction memory is read-only.")

    def dump(self, start: int = 0, end: Optional[int] = None) -> None:
        super().dump(start, end, prefix="IMEM ")


class DataMemory(_BaseMemory):
    """Writable data memory (DATA MEM)."""

    def load_data(self, hex_filename: str, start_addr: int = 0) -> None:
        words = self._load_hex_words(hex_filename, self.size - start_addr)
        for i, val in enumerate(words):
            addr = start_addr + i
            if addr >= self.size:
                raise MemoryError(f"Data file too large: exceeds memory size {self.size}.")
            self.data[addr] = val
        logger.info(
            "Loaded %d words from %s into data memory at address %d",
            len(words), hex_filename, start_addr,
        )

    def dump(self, start: int = 0, end: Optional[int] = None) -> None:
        super().dump(start, end, prefix="DMEM ")
