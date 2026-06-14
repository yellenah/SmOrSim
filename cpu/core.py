import copy
import logging

from cpu.memory import InstructionMemory, DataMemory
from cpu.registers import RegisterFile
from cpu.alu import ALU
from cpu.control_unit import ControlUnit

logger = logging.getLogger(__name__)

MAX_STATE_STACK = 500


class CPU:
    def __init__(self):
        self.imem = InstructionMemory()
        self.dmem = DataMemory()
        self.registers = RegisterFile()
        self.alu = ALU()
        self.cu = ControlUnit(self.imem, self.dmem, self.registers, self.alu)
        self.cycles = 0
        self.state_stack = []
        self.last_program_path = None

    def save_state(self):
        """Full snapshot of CPU + control state for backward stepping."""
        return {
            "PC": self.cu.PC,
            "IR": self.cu.IR,
            "phase": self.cu.phase,
            "next_phase": self.cu.next_phase,
            "cycle": self.cu.cycle,
            "running": self.cu.running,
            "regs": copy.deepcopy(self.registers.regs),
            "imem": copy.deepcopy(self.imem.data),
            "dmem": copy.deepcopy(self.dmem.data),
            "signals": copy.deepcopy(self.cu.signals),
        }

    def restore_state(self, snapshot):
        """Restore CPU and CU state from snapshot."""
        self.cu.PC = snapshot["PC"]
        self.cu.IR = snapshot["IR"]
        self.cu.phase = snapshot["phase"]
        self.cu.next_phase = snapshot.get("next_phase", "FETCH")
        self.cu.cycle = snapshot["cycle"]
        self.cu.running = snapshot["running"]
        self.registers.regs = copy.deepcopy(snapshot["regs"])
        self.imem.data = copy.deepcopy(snapshot["imem"])
        self.dmem.data = copy.deepcopy(snapshot["dmem"])
        self.cu.signals = copy.deepcopy(snapshot["signals"])
        self.cycles = self.cu.cycle

    def _push_state(self, state):
        self.state_stack.append(state)
        if len(self.state_stack) > MAX_STATE_STACK:
            self.state_stack.pop(0)

    def clock_forward(self):
        if self.cu.phase == "FETCH" or self.cu.phase is None:
            self._push_state({"marker": True, "cycle": self.cu.cycle})
        self._push_state(self.save_state())

        signals = self.cu.clock()
        self.cycles = self.cu.cycle
        return signals

    def instr_forward(self):
        start_cycle = self.cu.cycle
        collected = []
        while self.cu.running:
            s = self.clock_forward()
            collected.append(s)
            if self.cu.phase == "FETCH" and self.cu.cycle != start_cycle:
                break
        self.cycles = self.cu.cycle
        return collected

    def clock_backward(self):
        if not self.state_stack:
            return None
        while self.state_stack:
            snap = self.state_stack.pop()
            if "marker" not in snap:
                self.restore_state(snap)
                return snap["signals"]
        return None

    def instr_backward(self):
        if not self.state_stack:
            return None
        last_snap = None
        while self.state_stack:
            snap = self.state_stack.pop()
            if "marker" in snap:
                break
            last_snap = snap
        if last_snap:
            self.restore_state(last_snap)
            return last_snap["signals"]
        return None

    def reset(self):
        mem_path = self.last_program_path
        self.__init__()
        if mem_path:
            try:
                self.load_program(mem_path)
                logger.info("Reloaded program: %s", mem_path)
            except OSError as e:
                logger.warning("Could not reload program: %s", e)

    def load_program(self, path):
        """Load program into instruction memory."""
        self.imem.load_program(path)
        self.last_program_path = path
        self.cu.PC = 0
        self.cu.phase = None
        self.cu.next_phase = "FETCH"
        self.cu.running = True
        self.cycles = 0
        self.state_stack.clear()

    def get_overlay_values(self):
        """Display-ready datapath values for the schematic overlay."""
        return self.cu.get_overlay_values()
