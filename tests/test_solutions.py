"""Optional: compare ggasm with llvm-mc on a directory of course solutions.

    GGASM_SOLUTIONS=~/cs315-f26/solutions LLVM_BIN=/opt/homebrew/opt/llvm/bin pytest tests/test_solutions.py

Each *_s.s file is assembled together with any files in the same directory
that define the labels it calls.
"""

import os
import re
from pathlib import Path

import pytest

from ggasm import assemble_files
from llvm_ref import llvm_available, llvm_words_files

SOLUTIONS = os.environ.get("GGASM_SOLUTIONS")
pytestmark = pytest.mark.skipif(not SOLUTIONS or not llvm_available(),
                                reason="set GGASM_SOLUTIONS and make llvm-mc available")

LABEL = re.compile(r"^\s*([A-Za-z_]\w*):", re.M)
CALL = re.compile(r"^\s*(?:call|tail|jal|j)\s+([A-Za-z_]\w*)\s*(?:#.*)?$", re.M)


def units():
    if not SOLUTIONS:
        return []
    result = []
    for path in sorted(Path(SOLUTIONS).expanduser().glob("*/*_s.s")):
        unit = [path]
        defined = set(LABEL.findall(path.read_text()))
        for target in set(CALL.findall(path.read_text())) - defined:
            for other in sorted(path.parent.glob("*_s.s")):
                if other not in unit and target in LABEL.findall(other.read_text()):
                    unit.append(other)
                    break
        result.append(unit)
    return result


@pytest.mark.parametrize("unit", units(), ids=lambda u: "+".join(p.name for p in u))
def test_solution_matches_llvm(unit):
    sources = [(str(p), p.read_text()) for p in unit]
    program = assemble_files(sources)
    expected = llvm_words_files([text for _, text in sources])
    for (address, word, stmt), want in zip(program.listing, expected):
        assert word == want, f"{stmt.filename}:{stmt.line}: {stmt.text}: got {word:08x}, want {want:08x}"
    assert len(program.words) == len(expected)
