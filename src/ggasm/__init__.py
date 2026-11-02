"""ggasm: a small, readable RISC-V (RV64IM) assembler for teaching.

    from ggasm import assemble
    program = assemble(source_text)
    program.words      # list of 32-bit instruction words
"""
# Import submodule files by name for Pyodide loader purposes
from . import _rv64_parser, assembler, encoder, errors, opcodes, parser
from .assembler import Program, assemble, assemble_files
from .errors import AsmError, Diagnostic

__all__ = ["AsmError", "Diagnostic", "Program", "assemble", "assemble_files"]
