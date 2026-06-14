import re
import sys
from typing import List, Optional

from isa import ISA
from assembler.errors import AsmSyntaxError

REGISTER_PATTERN = re.compile(r"^R[0-7]$")
LABEL_PATTERN = re.compile(r"^\s*([A-Za-z_]\w*):")
INSTR_PATTERN = re.compile(r"^\s*([A-Za-z]+)(.*)$")


class Instruction:
    def __init__(self, label=None, opcode=None, args=None, line_num=0):
        self.label = label
        self.opcode = opcode
        self.args = args or []
        self.line_num = line_num

    def __repr__(self):
        return f"Instruction(label={self.label}, opcode={self.opcode}, args={self.args})"


def parse_asm(text: str) -> List[Instruction]:
    """Parse assembly source text and return a list of Instruction objects."""
    return _parse_lines(text.splitlines())


def parse_asm_file(filename: str) -> List[Instruction]:
    """Parse an assembly file and return a list of Instruction objects."""
    with open(filename, "r") as f:
        return _parse_lines(f.readlines())


def _parse_lines(lines: List[str]) -> List[Instruction]:
    instructions: List[Instruction] = []

    for i, raw_line in enumerate(lines):
        original_line = raw_line.strip()
        line = raw_line.split(";")[0].strip()
        if not line:
            continue

        label = None
        opcode = None
        args: List[str] = []

        label_match = LABEL_PATTERN.match(line)
        if label_match:
            label = label_match.group(1)
            line = line[label_match.end():].strip()

        instr_match = INSTR_PATTERN.match(line)
        if instr_match:
            opcode = instr_match.group(1).upper()
            args_str = instr_match.group(2).strip()
            if args_str:
                args = [a.strip() for a in args_str.split(",") if a.strip()]

        if opcode:
            if opcode not in ISA:
                raise AsmSyntaxError(
                    i + 1, f"Unknown instruction '{opcode}' → {original_line}"
                )

            expected_args = ISA[opcode]
            if len(args) != expected_args:
                raise AsmSyntaxError(
                    i + 1,
                    f"'{opcode}' expects {expected_args} args, got {len(args)} → {original_line}",
                )

            for arg in args:
                if arg.startswith("R") and not REGISTER_PATTERN.match(arg):
                    raise AsmSyntaxError(
                        i + 1, f"Invalid register name '{arg}' → {original_line}"
                    )

            instructions.append(Instruction(label, opcode, args, i + 1))

        elif label:
            instructions.append(Instruction(label, None, [], i + 1))

    return instructions


if __name__ == "__main__":
    import pprint

    asm_file = sys.argv[1] if len(sys.argv) > 1 else "examples/example3.asm"
    result = parse_asm_file(asm_file)
    pprint.pp(result)
