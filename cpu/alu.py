"""
Table-driven ALU that supports dynamically configured operations.

Operations are defined in isa_config.yaml under 'alu_operations' as
Python expressions using 'a' and 'b' as the two operands.
"""

from typing import Callable, Dict

from isa_loader import get_isa_config


def _build_alu_ops() -> Dict[str, Callable[[int, int], int]]:
    """Compile ALU operation expressions from config into callable functions."""
    cfg = get_isa_config()
    ops: Dict[str, Callable[[int, int], int]] = {}

    for name, expr in cfg.alu_operations.items():
        fn = eval(f"lambda a, b: {expr}")
        ops[name] = fn

    return ops


class ALU:
    """
    Table-driven ALU with configurable operations.
    Keeps last_op/operands/result so the GUI can highlight values.
    All results are 16-bit (masked).
    """

    def __init__(self):
        self.last_op = None
        self.last_a = None
        self.last_b = None
        self.last_result = None
        self._ops = _build_alu_ops()

    @staticmethod
    def _mask16(x: int) -> int:
        return x & 0xFFFF

    def execute(self, op: str, a: int, b: int = 0) -> int:
        self.last_op = op
        self.last_a = a & 0xFFFF
        self.last_b = b & 0xFFFF

        op_lower = op.lower()
        if op_lower not in self._ops:
            raise ValueError(f"Unknown ALU op: {op}")

        res = self._ops[op_lower](self.last_a, self.last_b)
        self.last_result = self._mask16(res)
        return self.last_result

    @property
    def supported_ops(self) -> list:
        """Return list of supported ALU operation names."""
        return list(self._ops.keys())
