"""Command line: python -m ggasm [--hex | -o FILE] file.s [file.s ...]

By default, prints a listing of address, instruction word and source line.
"""

import argparse
import sys

from .assembler import assemble_files
from .errors import AsmError


def main(argv=None):
    ap = argparse.ArgumentParser(prog="ggasm", description="Assemble RISC-V RV64IM source files")
    ap.add_argument("files", nargs="+", help="assembly files, assembled together as one program")
    ap.add_argument("--hex", action="store_true", help="print only the instruction words, one per line")
    ap.add_argument("-o", "--output", help="write words to FILE: little-endian binary if it ends in .bin, else hex text")
    args = ap.parse_args(argv)

    sources = []
    for path in args.files:
        with open(path) as f:
            sources.append((path, f.read()))
    try:
        program = assemble_files(sources)
    except AsmError as e:
        print(e, file=sys.stderr)
        return 1

    if args.output and args.output.endswith(".bin"):
        with open(args.output, "wb") as f:
            for word in program.words:
                f.write(word.to_bytes(4, "little"))
    elif args.output:
        with open(args.output, "w") as f:
            f.writelines(f"{word:08x}\n" for word in program.words)
    elif args.hex:
        for word in program.words:
            print(f"{word:08x}")
    else:
        last = None
        for address, word, stmt in program.listing:
            text = stmt.text if stmt is not last else ""
            print(f"{address:04x}: {word:08x}  {text}")
            last = stmt
    return 0


if __name__ == "__main__":
    sys.exit(main())
