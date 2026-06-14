import sys

from cpu.core import CPU


class Debugger:
    """Interactive debugger for the modular CPU through CLI."""

    def __init__(self, cpu: CPU):
        self.cpu = cpu
        self.breakpoints = set()
        self.last_cmd = None
        self.last_signals = None

    def run_cli(self):
        print("CPU Debugger (CLI mode)")
        print("Commands:")
        print("  step / s       → execute one instruction")
        print("  run / r        → run until HALT or breakpoint")
        print("  break <addr>   → set breakpoint at address")
        print("  cont / c       → continue after breakpoint")
        print("  regs           → show registers")
        print("  imem [start end] → show instruction memory")
        print("  dmem [start end] → show data memory")
        print("  last           → show last executed signals")
        print("  reset          → reset CPU")
        print("  quit / q       → exit debugger\n")

        while True:
            try:
                cmd = input("(debug) ").strip()
            except EOFError:
                break

            if not cmd:
                cmd = self.last_cmd
            if not cmd:
                continue
            self.last_cmd = cmd

            parts = cmd.split()
            action = parts[0]
            args = parts[1:]

            if action in ("step", "s"):
                self.step()

            elif action in ("run", "r", "cont", "c"):
                self.run_until_breakpoint()

            elif action == "break":
                if not args:
                    print("Usage: break <address>")
                else:
                    addr = int(args[0], 0)
                    self.breakpoints.add(addr)
                    print(f"Breakpoint set at {addr}")

            elif action == "regs":
                self.cpu.registers.dump()

            elif action == "imem":
                start = int(args[0], 0) if args else 0
                end = int(args[1], 0) if len(args) > 1 else start + 16
                self.cpu.imem.dump(start, end)

            elif action == "dmem":
                start = int(args[0], 0) if args else 0
                end = int(args[1], 0) if len(args) > 1 else start + 16
                self.cpu.dmem.dump(start, end)

            elif action == "mem":
                start = int(args[0], 0) if args else 0
                end = int(args[1], 0) if len(args) > 1 else start + 16
                self.cpu.imem.dump(start, end)

            elif action == "last":
                self.show_last_signals()

            elif action == "reset":
                self.cpu.reset()

            elif action in ("quit", "q", "exit"):
                print("Exiting debugger.")
                break

            else:
                print(f"Unknown command: {action}")

    def step(self):
        if not self.cpu.cu.running:
            print("HALT reached. Reset to rerun.")
            return
        collected = self.cpu.instr_forward()
        if collected:
            self.last_signals = collected[-1]
            print(self._format_step(self.last_signals))

    def run_until_breakpoint(self):
        while self.cpu.cu.running:
            if self.cpu.cu.PC in self.breakpoints:
                print(f"Breakpoint hit at PC={self.cpu.cu.PC}")
                break
            collected = self.cpu.instr_forward()
            if collected:
                self.last_signals = collected[-1]
        if not self.cpu.cu.running:
            print("Program finished (HALT).")

    def _format_step(self, signals) -> str:
        op = signals.get("opcode", "?")
        phase = signals.get("phase", "?")
        pc = signals.get("PC_after", 0)
        return f"Step: {op} phase={phase} PC={pc}"

    def show_last_signals(self):
        sig = self.last_signals
        if not sig:
            print("No instruction executed yet.")
            return
        print("Last step signals:")
        for k, v in sig.items():
            print(f"  {k}: {v}")


if __name__ == "__main__":
    hexfile = sys.argv[1] if len(sys.argv) > 1 else "assembler/program.hex"
    cpu = CPU()
    cpu.load_program(hexfile)

    dbg = Debugger(cpu)
    dbg.run_cli()
