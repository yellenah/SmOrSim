"""Configuration for the LLM teaching assistant integration."""

import os
from dataclasses import dataclass, field
from pathlib import Path


def _default_system_prompt_path() -> str:
    return str(Path(__file__).resolve().parent.parent / "prompts" / "system.txt")


@dataclass
class LLMConfig:
    endpoint: str = "http://localhost:11434"
    model: str = "smorsim-ta"
    temperature: float = 0.3
    max_context_tokens: int = 4096
    include_program: bool = True
    include_cpu_state: bool = True
    system_prompt_path: str = field(default_factory=_default_system_prompt_path)

    def load_system_prompt(self) -> str:
        """Load the system prompt from the configured file path."""
        path = Path(self.system_prompt_path)
        if path.exists():
            return path.read_text(encoding="utf-8").strip()
        return "You are a teaching assistant for a CPU architecture course using SmOrSim."
