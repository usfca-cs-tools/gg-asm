"""Compare ggasm against llvm-mc's output for each program in tests/programs.
The expected words are checked in as .hex files (see scripts/make_golden.py)."""

from pathlib import Path

import pytest

from ggasm import assemble

PROGRAMS = sorted((Path(__file__).parent / "programs").glob("*.s"))


@pytest.mark.parametrize("path", PROGRAMS, ids=lambda p: p.name)
def test_matches_llvm(path):
    expected = [int(line, 16) for line in path.with_suffix(".hex").read_text().split()]
    program = assemble(path.read_text(), path.name)
    for (address, word, stmt), want in zip(program.listing, expected):
        assert word == want, f"{path.name}:{stmt.line}: {stmt.text}: got {word:08x}, want {want:08x}"
    assert len(program.words) == len(expected)
