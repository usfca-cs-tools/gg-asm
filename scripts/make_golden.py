"""Regenerate tests/programs/*.hex from tests/programs/*.s using llvm-mc.

The .hex files are checked in, so running the tests does not need LLVM.
Run this after adding or changing a test program:

    LLVM_BIN=/opt/homebrew/opt/llvm/bin python scripts/make_golden.py
"""

import sys
from pathlib import Path

from llvm_ref import llvm_available, llvm_words

PROGRAMS = Path(__file__).resolve().parent.parent / "tests" / "programs"


def main():
    if not llvm_available():
        sys.exit("llvm-mc and llvm-objcopy not found; set LLVM_BIN")
    for src in sorted(PROGRAMS.glob("*.s")):
        words = llvm_words(src.read_text())
        src.with_suffix(".hex").write_text("".join(f"{w:08x}\n" for w in words))
        print(f"{src.name}: {len(words)} words")


if __name__ == "__main__":
    main()
