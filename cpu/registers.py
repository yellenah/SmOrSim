class RegisterFile:
    """
    8 x 16-bit registers.
    R0 treated as normal, if we want to wire it to 0 can be done through lock_r0 = True
    """
    def __init__(self, num_regs: int = 8, lock_r0: bool = False):
        self.num = num_regs
        self.lock_r0 = lock_r0
        self.regs = [0] * num_regs
        self.last_read_idxs = []   # GUI
        self.last_write_idx = None # GUI

    def read(self, idx: int) -> int:
        self._check_idx(idx)
        self.last_read_idxs.append(idx)
        return self.regs[idx] & 0xFFFF

    def peek(self, idx: int) -> int:
        """Read without updating GUI trace."""
        self._check_idx(idx)
        return self.regs[idx] & 0xFFFF

    def write(self, idx: int, value: int):
        self._check_idx(idx)
        if self.lock_r0 and idx == 0:
            return
        self.regs[idx] = value & 0xFFFF
        self.last_write_idx = idx

    def _check_idx(self, idx: int):
        if not (0 <= idx < self.num):
            raise IndexError(f"Register index out of range: R{idx}")

    def dump(self):
        print("Registers:")
        for i, v in enumerate(self.regs):
            print(f"  R{i}: 0x{v:04X} ({v})")

    def clear_trace(self):
        self.last_read_idxs = []
        self.last_write_idx = None
