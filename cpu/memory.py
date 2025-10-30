class Memory:
    """
    Unified memory model used for both instruction and data.
    Stores 16-bit words.
    """
    def __init__(self, size_words: int = 256):
        self.data = [0] * size_words
        self.size = size_words
        self.last_access = None  # ("R"/"W", addr, value)

    def load_program(self, hex_filename: str):
        """
        Load one 16-bit hex word per line into memory starting at address 0.
        """
        count = 0
        with open(hex_filename) as f:
            for i, line in enumerate(f):
                line = line.strip()
                if not line:
                    continue
                val = int(line, 16) & 0xFFFF
                if i < self.size:
                    self.data[i] = val
                    count += 1
                else:
                    raise MemoryError("Program too large for memory.")
        print(f"Loaded {count} words from {hex_filename}")

    def read(self, addr: int) -> int:
        a = addr % self.size
        val = self.data[a]
        self.last_access = ("R", a, val)
        return val

    def write(self, addr: int, value: int):
        a = addr % self.size
        v = value & 0xFFFF
        self.data[a] = v
        self.last_access = ("W", a, v)

    def dump(self, start=0, end=None):
        end = self.size if end is None else min(end, self.size)
        for i in range(start, end):
            print(f"{i:03}: 0x{self.data[i]:04X}")


class InstructionMemory:
    """Read-only instruction memory (INS MEM)."""
    def __init__(self, size_words: int = 256):
        self.data = [0] * size_words
        self.size = size_words
        self.last_access = None

    def load_program(self, hex_filename: str):
        count = 0
        with open(hex_filename) as f:
            for i, line in enumerate(f):
                line = line.strip()
                if not line:
                    continue
                val = int(line, 16) & 0xFFFF
                if i >= self.size:
                    raise MemoryError("Program too large for instruction memory.")
                self.data[i] = val
                count += 1
        print(f"Loaded {count} words from {hex_filename} into instruction memory")

    def read(self, addr: int) -> int:
        a = addr % self.size
        val = self.data[a]
        self.last_access = ("R", a, val)
        return val

    def write(self, addr: int, value: int):
        raise PermissionError("Instruction memory is read-only.")

    def dump(self, start=0, end=None):
        end = self.size if end is None else min(end, self.size)
        for i in range(start, end):
            print(f"IMEM {i:03}: 0x{self.data[i]:04X}")


class DataMemory:
    """Writable data memory (DATA MEM)."""
    def __init__(self, size_words: int = 256):
        self.data = [0] * size_words
        self.size = size_words
        self.last_access = None

    def read(self, addr: int) -> int:
        a = addr % self.size
        val = self.data[a]
        self.last_access = ("R", a, val)
        return val

    def write(self, addr: int, value: int):
        a = addr % self.size
        v = value & 0xFFFF
        self.data[a] = v
        self.last_access = ("W", a, v)

    def load_data(self, hex_filename: str, start_addr: int = 0):
        count = 0
        with open(hex_filename) as f:
            for i, line in enumerate(f):
                line = line.strip()
                if not line:
                    continue
                val = int(line, 16) & 0xFFFF
                addr = start_addr + i
                if addr >= self.size:
                    raise MemoryError(f"Data file too large: exceeds memory size {self.size}.")
                self.data[addr] = val
                count += 1
        print(f"Loaded {count} words from {hex_filename} into data memory at address {start_addr}")

    def dump(self, start=0, end=None):
        end = self.size if end is None else min(end, self.size)
        for i in range(start, end):
            print(f"DMEM {i:03}: 0x{self.data[i]:04X}")
