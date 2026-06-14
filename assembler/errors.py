class AssemblerError(Exception):
    """Base exception for assembler parse/encode failures."""

    def __init__(self, line: int, message: str):
        super().__init__(f"Line {line}: {message}")
        self.line = line
        self.message = message


class AsmSyntaxError(AssemblerError):
    """Syntax error while parsing assembly source."""
