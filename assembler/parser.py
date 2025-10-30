import re
import sys

class AsmSyntaxError(Exception):
    def __init__(self, line, message):
        super().__init__(f"Line {line}: {message}")
        self.line = line
        self.message = message


class Instruction:
    def __init__(self, label=None, opcode=None, args=None, line_num=0):
        self.label = label
        self.opcode = opcode
        self.args = args or []
        self.line_num = line_num

    def __repr__(self):
        return f"Instruction(label={self.label}, opcode={self.opcode}, args={self.args})"


ISA = {
    # R
    "ADD": 3, "SUB": 3, "AND": 3, "OR": 3, "XOR": 3,
    "MOV": 2, "NOT": 2,
    # I
    "SLL": 3, "LD": 2, "ST": 2,
    "BEQ": 3, "BNEQ": 3, "BLT": 3, "BEGT": 3,
    # J
    "J": 1,
    # Spec
    "HALT": 0
}

REGISTER_PATTERN = re.compile(r"^R[0-7]$")
label_pattern = re.compile(r'^\s*([A-Za-z_]\w*):')
instr_pattern = re.compile(r'^\s*([A-Za-z]+)(.*)$')


def parse_asm_file(filename):
    """
    Parse the given .asm file and return a list of Instruction objects.
    Performs syntax validation and basic error checking.
    """
    instructions = []

    with open(filename, 'r') as f:
        lines = f.readlines()

    for i, line in enumerate(lines):
        original_line = line.strip()
        line = line.split(';')[0].strip()  # remove comments
        if not line:
            continue

        label = None
        opcode = None
        args = []

        # Check for label
        label_match = label_pattern.match(line)
        if label_match:
            label = label_match.group(1)
            line = line[label_match.end():].strip()

        # Check for instruction
        instr_match = instr_pattern.match(line)
        if instr_match:
            opcode = instr_match.group(1).upper()
            args_str = instr_match.group(2).strip()
            if args_str:
                args = [a.strip() for a in args_str.split(',') if a.strip()]

        # Validation
        if opcode:
            if opcode not in ISA:
                print(f"Error (line {i+1}): Unknown instruction '{opcode}' → {original_line}")
                raise AsmSyntaxError(i+1, f"Error (line {i+1}): Unknown instruction '{opcode}' → {original_line}")

            expected_args = ISA[opcode]
            if len(args) != expected_args:
                print(f"Error (line {i+1}): '{opcode}' expects {expected_args} args, got {len(args)} → {original_line}")
                raise AsmSyntaxError(i + 1, f"Error (line {i + 1}): '{opcode}' expects {expected_args} args, got {len(args)} → {original_line}")

            # Check register format
            for a in args:
                if a.startswith("R") and not REGISTER_PATTERN.match(a):
                    print(f"Error (line {i+1}): Invalid register name '{a}' → {original_line}")
                    raise AsmSyntaxError(i + 1, f"Error (line {i+1}): Invalid register name '{a}' → {original_line}")

            instructions.append(Instruction(label, opcode, args, i+1))

        elif label:
            instructions.append(Instruction(label, None, [], i+1))

    return instructions


if __name__ == "__main__":
    import pprint
    asm_file = sys.argv[1] if len(sys.argv) > 1 else "../examples/example3.asm"
    result = parse_asm_file(asm_file)
    pprint.pp(result)
