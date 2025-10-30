class ALU:
    """
    Pure-functional ALU with a tiny bit of state for UI introspection.
    Keeps last_op/operands/result so the GUI can highlight values.
    All results are 16-bit (masked).
    """
    def __init__(self):
        self.last_op = None
        self.last_a = None
        self.last_b = None
        self.last_result = None

    @staticmethod
    def _mask16(x: int) -> int:
        return x & 0xFFFF

    def execute(self, op: str, a: int, b: int = 0) -> int:
        self.last_op = op
        self.last_a = a & 0xFFFF
        self.last_b = b & 0xFFFF

        if op == "ADD":
            res = (self.last_a + self.last_b)
        elif op == "SUB":
            res = (self.last_a - self.last_b)
        elif op == "AND":
            res = (self.last_a & self.last_b)
        elif op == "OR":
            res = (self.last_a | self.last_b)
        elif op == "XOR":
            res = (self.last_a ^ self.last_b)
        elif op == "SLL":
            res = self.last_a << (self.last_b & 0xF)
        elif op == "NOT":
            res = (~self.last_a)
        elif op == "MOV":
            res = self.last_a
        else:
            raise ValueError(f"Unknown ALU op: {op}")

        self.last_result = self._mask16(res)
        return self.last_result
