import sys

OPCODES = {
    "ADD": 0b0000,
    "SUB": 0b0001,
    "AND": 0b0010,
    "OR":  0b0011,
    "XOR": 0b0100,
    "SLL":0b0101,
    "LD":  0b0110,
    "ST":  0b0111,
    "BEQ": 0b1000,
    "BNEQ":0b1001,
    "BLT": 0b1010,
    "BEGT":0b1011,
    "J":   0b1100,
    "MOV": 0b1101,
    "NOT": 0b1110,
    "HALT":0b1111
}


def reg_num(r):
    """
    Convert register name 'R0'..'R7' → int.
    """
    return int(r[1]) if r.startswith('R') else 0


def sign_extend_6bit(value):
    """
    Ensure immediate fits into 6 bits signed (-32..31).
    """
    if value < -32 or value > 31:
        raise ValueError(f"Immediate value {value} out of 6-bit range (-32..31)")
    if value < 0:
        value = (1 << 6) + value  # drugi komplement
    return value


def encode_instruction(instr, labels, pc):
    """
    Encode a single instruction object into a 16-bit integer.
    """
    op = instr.opcode
    code = OPCODES[op] << 12

    if op in ["ADD", "SUB", "AND", "OR", "XOR", "SLL"]:
        # R: opcode | rs | rt | rd | unused(3)
        rs = reg_num(instr.args[0])
        rt = reg_num(instr.args[1])
        rd = reg_num(instr.args[2])
        code |= (rs << 9) | (rt << 6) | (rd << 3)


    elif op in ["MOV", "NOT"]:
        # R: opcode | rs | unused | rd
        rs = reg_num(instr.args[0])  # source
        rd = reg_num(instr.args[1])  # destination
        code |= (rs << 9) | (rd << 3)



    elif op in ["LD", "ST", "BEQ", "BNEQ", "BLT", "BEGT"]:
        if op in ["LD", "ST"]:
            rd_str = instr.args[0]
            addr_str = instr.args[1]
            print(instr.args)
            if "(" not in addr_str or ")" not in addr_str:
                raise ValueError(f"Invalid addressing mode at line {instr.line_num}: expected imm(Rsrc)")

            imm_part, rs_part = addr_str.split("(")
            rs_part = rs_part.strip(") \t")
            imm_val = int(imm_part)
            rs = reg_num(rs_part)
            rd = reg_num(rd_str)
            imm_val = sign_extend_6bit(imm_val)
            print(rs)
            print(rd)
            print(imm_val)
            code |= (rs << 9) | (rd << 6) | imm_val
        else:
            rs = reg_num(instr.args[0])
            rd = reg_num(instr.args[1])
            label = instr.args[2]
            if label not in labels:
                raise ValueError(f"Undefined label '{label}' at line {instr.line_num}")
            target_addr = labels[label]
            imm_val = sign_extend_6bit(target_addr - (pc + 1))
            code |= (rs << 9) | (rd << 6) | imm_val


    elif op == "J":
        # J: opcode | 12-bit address
        target = instr.args[0]
        if target.isdigit() or (target.startswith('-') and target[1:].isdigit()):
            addr = int(target)
        else:
            if target not in labels:
                raise ValueError(f"Undefined label '{target}' at line {instr.line_num}")
            addr = labels[target]
        if addr < 0 or addr > 0xFFF:
            raise ValueError(f"Jump address {addr} out of range (0..4095)")
        code |= addr

    elif op == "HALT":
        pass

    else:
        raise ValueError(f"Unknown opcode {op} (line {instr.line_num})")

    return code


def encode_program(instructions):
    """
    Encode full instruction list into binary words.
    Returns (machine_code_list, label_table)
    """
    labels = {}
    addr = 0
    for instr in instructions:
        if instr.label:
            if instr.label in labels:
                raise ValueError(f"Duplicate label '{instr.label}' at line {instr.line_num}")
            labels[instr.label] = addr
        if instr.opcode:
            addr += 1

    machine_code = []
    pc = 0
    for instr in instructions:
        if instr.opcode:
            encoded = encode_instruction(instr, labels, pc)
            machine_code.append(encoded)
            pc += 1

    return machine_code, labels


def write_hex_file(machine_code, filename="program.hex"):
    with open(filename, 'w') as f:
        for word in machine_code:
            f.write(f"{word:04X}\n")
    print(f"Wrote {len(machine_code)} instructions to {filename}")


if __name__ == "__main__":
    from assembler.parser import parse_asm_file

    asm_file = sys.argv[1] if len(sys.argv) > 1 else ("../examples/example3.asm")
    instrs = parse_asm_file(asm_file)
    mc, labels = encode_program(instrs)

    print("Labels:")
    for k, v in labels.items():
        print(f"  {k}: {v}")

    print("\nMachine code:")
    for i, code in enumerate(mc):
        print(f"{i:03}: {code:016b} ({code:04X})")

    write_hex_file(mc)
