# ggasm

[![Tests](https://github.com/usfca-cs-tools/gg-asm/actions/workflows/test.yml/badge.svg)](https://github.com/usfca-cs-tools/gg-asm/actions/workflows/test.yml)

A small, readable RISC-V assembler for teaching. It turns RV64IM assembly
language into 32-bit instruction words, and runs under Pyodide in a web
browser with no Python packages to install.

```python
from ggasm import assemble

program = assemble("""
    li a0, 5
loop:
    addi a0, a0, -1
    bnez a0, loop
    ret
""")
[f"{w:08x}" for w in program.words]
# ['00500513', 'fff50513', 'fe051ee3', '00008067']
```

```sh
python -m ggasm fib.s                       # listing: address, word, source
python -m ggasm --hex fib.s                 # words only
python -m ggasm -o fib.bin main.s fib.s     # little-endian binary
```

## How it works

| Piece | File | What it does |
|---|---|---|
| Grammar | `src/ggasm/rv64.lark` | The syntax of the assembly language, in EBNF |
| Parser | `src/ggasm/_rv64_parser.py` | Generated from the grammar by [Lark](https://github.com/lark-parser/lark) at build time |
| Statements | `src/ggasm/parser.py` | Turns the parse tree into labels, directives and instructions |
| Opcode table | `src/ggasm/opcodes.py` | Encodings copied from the official [riscv-opcodes](https://github.com/riscv/riscv-opcodes) tables |
| Encoder | `src/ggasm/encoder.py` | Places operand fields in the instruction word, splitting up the S, B and J immediates |
| Assembler | `src/ggasm/assembler.py` | Expands pseudo-instructions, assigns addresses to labels, checks operands and encodes |

## The assembly language

ggasm accepts a subset of the GNU assembler's RISC-V syntax: enough for
user-mode RV64IM functions, with clear errors for anything outside it.

**Instructions:** all of RV64I and RV64M except `fence`: `lui auipc jal jalr`,
branches `beq bne blt bge bltu bgeu`, loads `lb lh lw ld lbu lhu lwu`,
stores `sb sh sw sd`, `addi slti sltiu xori ori andi slli srli srai`,
`add sub sll slt sltu xor srl sra or and`, the `*w` forms `addiw slliw srliw
sraiw addw subw sllw srlw sraw`, `mul mulh mulhsu mulhu div divu rem remu`,
`mulw divw divuw remw remuw`, `ecall ebreak`, and `unimp` (`0xc0001073`,
an illegal instruction that traps).

**Pseudo-instructions:** `nop li la mv not neg negw sext.w zext.b seqz snez
sltz sgtz beqz bnez blez bgez bltz bgtz bgt ble bgtu bleu j jal jr jalr ret
call tail`.

**Immediate operands to register instructions:** as in GNU `as` and
llvm-mc, `add and or xor slt sltu sll srl sra addw sllw srlw sraw` with an
immediate in place of the second source register are assembled as the
immediate instruction, so `sll t0, a1, 2` is `slli t0, a1, 2` and
`add sp, sp, -16` is `addi sp, sp, -16`. Instructions with no immediate form,
such as `sub` and `mul`, still need a register.

**Syntax:** `#` and `/* ... */` comments; `label:` on its own line or before
an instruction; registers `x0`-`x31` or ABI names (`zero ra sp gp tp t0-t6
s0-s11 fp a0-a7`); decimal, `0x` hex, `0b` binary and `'c'` character
immediates (with `\0 \n \t \r \\ \' \"`); memory operands `8(sp)` or `(sp)`.

**Directives:** `.text`, `.global name` and `.globl name`.

**Several files:** `assemble_files([(name, text), ...])` or
`python -m ggasm a.s b.s` builds one program from several files. As with a
real assembler and linker, each file's labels are private to it unless the
file declares them `.global`.

### Differences from the GNU assembler

These are deliberate, to keep the language small and regular:

- `li` takes 32-bit signed values: `addi` if the value fits in 12 bits,
  otherwise `lui` then `addiw`. A 64-bit literal that is a sign-extended
  32-bit value, like `0xFFFFFFFFFFFFFFFF` (-1), is fine.
- No data sections or data directives (`.data`, `.word`, `.string`, ...).
- `'\0'` is 0, as in C. (llvm-mc assembles it as the character `'0'`.)

## Building for Pyodide

The generated parser is not checked in. Generate it with:

```sh
npm install
npm run gen:parser        # writes src/ggasm/_rv64_parser.py
npm run test:pyodide      # assembles tests/programs under Pyodide
```

`gen:parser` runs Lark inside Pyodide under Node, so the build needs no
Python. The generated parser, and so all of ggasm at run time, uses only the
Python standard library. To use ggasm in a web app, copy the `.py` files in
`src/ggasm/` into Pyodide's file system as a `ggasm` package, for example with
a Vite static copy of `src/ggasm/*` as `golden-gates` does for `ggl`.

Without the generated parser, ggasm builds the same parser from
`rv64.lark` using the `lark` package, which is convenient during development.

## Tests

```sh
pip install -e ".[test]"
pytest
```

`tests/programs/*.s` are assembled and compared with `*.hex`, the words that
LLVM's assembler produces for the same source. The `.hex` files are checked
in; to regenerate them after changing a program:

```sh
LLVM_BIN=/opt/homebrew/opt/llvm/bin python scripts/make_golden.py
```

`tests/test_solutions.py` compares ggasm with llvm-mc on a directory of
course solutions, assembling each `*_s.s` file with the files that define
the functions it calls:

```sh
GGASM_SOLUTIONS=~/cs315-f26/solutions LLVM_BIN=/opt/homebrew/opt/llvm/bin pytest tests/test_solutions.py
```

## License

MIT, except as noted in [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md):
the opcode table from riscv-opcodes (BSD 3-Clause) and the generated parser
(MPL 2.0).
