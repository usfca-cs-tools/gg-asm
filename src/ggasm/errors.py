"""Error reporting in the familiar compiler format: file:line:col: error: message"""

from dataclasses import dataclass


@dataclass
class Diagnostic:
    filename: str
    line: int
    column: int
    message: str

    def __str__(self):
        return f"{self.filename}:{self.line}:{self.column}: error: {self.message}"


class AsmError(Exception):
    """Raised when the source has one or more errors. `diagnostics` holds
    every error found, in source order."""

    def __init__(self, diagnostics):
        self.diagnostics = list(diagnostics)
        super().__init__("\n".join(str(d) for d in self.diagnostics))
