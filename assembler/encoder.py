import sys
from typing import Dict, List, Tuple

from isa import (
    BR_OPS,
    HALT_OPS,
    JUMP_ADDR_MAX,
    MEM_OPS,
    OPCODES,
    R2_OPS,
    R3_OPS,
    encode_imm6,
)
from assembler.errors import AssemblerError


def reg_num(reg: str, line_num: int = 0) -> int:
    """Convert register name 'R0'..'R7' to int."""
    if not reg.startswith("R"):
        raise AssemblerError(line_num, f"Expected register, got '{reg}'")
    try:
        num = int(reg[1:])
    except ValueError as exc:
        raise AssemblerError(line_num, f"Invalid register name '{reg}'") from exc
    if not 0 <= num <= 7:
        raise AssemblerError(line_num, f"Register index out of range: '{reg}'")
    return num


def encode_instruction(instr, labels: Dict[str, int], pc: int) -> int:
    """Encode a single instruction object into a 16-bit integer."""
    op = instr.opcode
    line = instr.line_num
    code = OPCODES[op] << 12

    if op in R3_OPS:
        rs = reg_num(instr.args[0], line)
        rt = reg_num(instr.args[1], line)
        rd = reg_num(instr.args[2], line)
        code |= (rs << 9) | (rt << 6) | (rd << 3)

    elif op in R2_OPS:
        rs = reg_num(instr.args[0], line)
        rd = reg_num(instr.args[1], line)
        code |= (rs << 9) | (rd << 3)

    elif op in MEM_OPS:
        rd_str = instr.args[0]
        addr_str = instr.args[1]
        if "(" not in addr_str or ")" not in addr_str:
            raise AssemblerError(
                line, f"Invalid addressing mode: expected imm(Rsrc), got '{addr_str}'"
            )

        imm_part, rs_part = addr_str.split("(", 1)
        rs_part = rs_part.rstrip(") \t")
        try:
            imm_val = int(imm_part)
        except ValueError as exc:
            raise AssemblerError(line, f"Invalid immediate '{imm_part}'") from exc
        rs = reg_num(rs_part, line)
        rd = reg_num(rd_str, line)
        imm_val = encode_imm6(imm_val)
        code |= (rs << 9) | (rd << 6) | imm_val

    elif op in BR_OPS:
        rs = reg_num(instr.args[0], line)
        rd = reg_num(instr.args[1], line)
        label = instr.args[2]
        if label not in labels:
            raise AssemblerError(line, f"Undefined label '{label}'")
        target_addr = labels[label]
        imm_val = encode_imm6(target_addr - (pc + 1))
        code |= (rs << 9) | (rd << 6) | imm_val

    elif op == "J":
        target = instr.args[0]
        if target.isdigit() or (target.startswith("-") and target[1:].isdigit()):
            addr = int(target)
        else:
            if target not in labels:
                raise AssemblerError(line, f"Undefined label '{target}'")
            addr = labels[target]
        if addr < 0 or addr > JUMP_ADDR_MAX:
            raise AssemblerError(line, f"Jump address {addr} out of range (0..{JUMP_ADDR_MAX})")
        code |= addr

    elif op in HALT_OPS:
        pass

    else:
        raise AssemblerError(line, f"Unknown opcode {op}")

    return code


def encode_program(instructions) -> Tuple[List[int], Dict[str, int]]:
    """Encode full instruction list into binary words."""
    labels: Dict[str, int] = {}
    addr = 0
    for instr in instructions:
        if instr.label:
            if instr.label in labels:
                raise AssemblerError(instr.line_num, f"Duplicate label '{instr.label}'")
            labels[instr.label] = addr
        if instr.opcode:
            addr += 1

    machine_code: List[int] = []
    pc = 0
    for instr in instructions:
        if instr.opcode:
            encoded = encode_instruction(instr, labels, pc)
            machine_code.append(encoded)
            pc += 1

    return machine_code, labels


def write_hex_file(machine_code: List[int], filename: str = "program.hex") -> None:
    with open(filename, "w") as f:
        for word in machine_code:
            f.write(f"{word:04X}\n")


if __name__ == "__main__":
    from assembler.parser import parse_asm_file

    asm_file = sys.argv[1] if len(sys.argv) > 1 else "examples/example3.asm"
    instrs = parse_asm_file(asm_file)
    mc, labels = encode_program(instrs)

    print("Labels:")
    for k, v in labels.items():
        print(f"  {k}: {v}")

    print("\nMachine code:")
    for i, code in enumerate(mc):
        print(f"{i:03}: {code:016b} ({code:04X})")

    write_hex_file(mc, "assembler/program.hex")
    print(f"Wrote {len(mc)} instructions to assembler/program.hex")
