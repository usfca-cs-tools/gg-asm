"""Instruction encodings, taken from the official RISC-V opcode tables.

The table below is copied verbatim from https://github.com/riscv/riscv-opcodes
(files extensions/rv_i, rv64_i, rv_m and rv64_m at commit 5783cf3), keeping only
the instructions ggasm supports, plus ``unimp`` at the end. Each line is:

    mnemonic  <operand fields>  <fixed bit ranges>

A fixed bit range like ``14..12=5`` means bits 14 through 12 of the
instruction word always hold the value 5. An operand field like ``rd`` is
filled in from the assembly source; ARG_LUT says which bits it occupies.

riscv-opcodes is Copyright (c) 2022 RISC-V International and is distributed
under the BSD 3-Clause License; see THIRD_PARTY_LICENSES.md.
"""

from dataclasses import dataclass

RISCV_OPCODES = """
# rv_i
lui     rd imm20 6..2=0x0D 1..0=3
auipc   rd imm20 6..2=0x05 1..0=3
jal     rd jimm20                          6..2=0x1b 1..0=3
jalr    rd rs1 imm12              14..12=0 6..2=0x19 1..0=3
beq     bimm12hi rs1 rs2 bimm12lo 14..12=0 6..2=0x18 1..0=3
bne     bimm12hi rs1 rs2 bimm12lo 14..12=1 6..2=0x18 1..0=3
blt     bimm12hi rs1 rs2 bimm12lo 14..12=4 6..2=0x18 1..0=3
bge     bimm12hi rs1 rs2 bimm12lo 14..12=5 6..2=0x18 1..0=3
bltu    bimm12hi rs1 rs2 bimm12lo 14..12=6 6..2=0x18 1..0=3
bgeu    bimm12hi rs1 rs2 bimm12lo 14..12=7 6..2=0x18 1..0=3
lb      rd rs1       imm12 14..12=0 6..2=0x00 1..0=3
lh      rd rs1       imm12 14..12=1 6..2=0x00 1..0=3
lw      rd rs1       imm12 14..12=2 6..2=0x00 1..0=3
lbu     rd rs1       imm12 14..12=4 6..2=0x00 1..0=3
lhu     rd rs1       imm12 14..12=5 6..2=0x00 1..0=3
sb     imm12hi rs1 rs2 imm12lo 14..12=0 6..2=0x08 1..0=3
sh     imm12hi rs1 rs2 imm12lo 14..12=1 6..2=0x08 1..0=3
sw     imm12hi rs1 rs2 imm12lo 14..12=2 6..2=0x08 1..0=3
addi    rd rs1 imm12           14..12=0 6..2=0x04 1..0=3
slti    rd rs1 imm12           14..12=2 6..2=0x04 1..0=3
sltiu   rd rs1 imm12           14..12=3 6..2=0x04 1..0=3
xori    rd rs1 imm12           14..12=4 6..2=0x04 1..0=3
ori     rd rs1 imm12           14..12=6 6..2=0x04 1..0=3
andi    rd rs1 imm12           14..12=7 6..2=0x04 1..0=3
add     rd rs1 rs2 31..25=0  14..12=0 6..2=0x0C 1..0=3
sub     rd rs1 rs2 31..25=32 14..12=0 6..2=0x0C 1..0=3
sll     rd rs1 rs2 31..25=0  14..12=1 6..2=0x0C 1..0=3
slt     rd rs1 rs2 31..25=0  14..12=2 6..2=0x0C 1..0=3
sltu    rd rs1 rs2 31..25=0  14..12=3 6..2=0x0C 1..0=3
xor     rd rs1 rs2 31..25=0  14..12=4 6..2=0x0C 1..0=3
srl     rd rs1 rs2 31..25=0  14..12=5 6..2=0x0C 1..0=3
sra     rd rs1 rs2 31..25=32 14..12=5 6..2=0x0C 1..0=3
or      rd rs1 rs2 31..25=0  14..12=6 6..2=0x0C 1..0=3
and     rd rs1 rs2 31..25=0  14..12=7 6..2=0x0C 1..0=3
ecall    31..20=0x000 19..7=0 6..2=0x1C 1..0=3
ebreak   31..20=0x001 19..7=0 6..2=0x1C 1..0=3

# rv64_i
lwu     rd rs1       imm12 14..12=6 6..2=0x00 1..0=3
ld      rd rs1       imm12 14..12=3 6..2=0x00 1..0=3
sd     imm12hi rs1 rs2 imm12lo 14..12=3 6..2=0x08 1..0=3
slli   rd rs1 31..26=0  shamtd 14..12=1 6..2=0x04 1..0=3
srli   rd rs1 31..26=0  shamtd 14..12=5 6..2=0x04 1..0=3
srai   rd rs1 31..26=16 shamtd 14..12=5 6..2=0x04 1..0=3
addiw   rd rs1 imm12            14..12=0 6..2=0x06 1..0=3
slliw   rd rs1 31..25=0  shamtw 14..12=1 6..2=0x06 1..0=3
srliw   rd rs1 31..25=0  shamtw 14..12=5 6..2=0x06 1..0=3
sraiw   rd rs1 31..25=32 shamtw 14..12=5 6..2=0x06 1..0=3
addw    rd rs1 rs2 31..25=0  14..12=0 6..2=0x0E 1..0=3
subw    rd rs1 rs2 31..25=32 14..12=0 6..2=0x0E 1..0=3
sllw    rd rs1 rs2 31..25=0  14..12=1 6..2=0x0E 1..0=3
srlw    rd rs1 rs2 31..25=0  14..12=5 6..2=0x0E 1..0=3
sraw    rd rs1 rs2 31..25=32 14..12=5 6..2=0x0E 1..0=3

# rv_m
mul     rd rs1 rs2 31..25=1 14..12=0 6..2=0x0C 1..0=3
mulh    rd rs1 rs2 31..25=1 14..12=1 6..2=0x0C 1..0=3
mulhsu  rd rs1 rs2 31..25=1 14..12=2 6..2=0x0C 1..0=3
mulhu   rd rs1 rs2 31..25=1 14..12=3 6..2=0x0C 1..0=3
div     rd rs1 rs2 31..25=1 14..12=4 6..2=0x0C 1..0=3
divu    rd rs1 rs2 31..25=1 14..12=5 6..2=0x0C 1..0=3
rem     rd rs1 rs2 31..25=1 14..12=6 6..2=0x0C 1..0=3
remu    rd rs1 rs2 31..25=1 14..12=7 6..2=0x0C 1..0=3

# rv64_m
mulw    rd rs1 rs2 31..25=1 14..12=0 6..2=0x0E 1..0=3
divw    rd rs1 rs2 31..25=1 14..12=4 6..2=0x0E 1..0=3
divuw   rd rs1 rs2 31..25=1 14..12=5 6..2=0x0E 1..0=3
remw    rd rs1 rs2 31..25=1 14..12=6 6..2=0x0E 1..0=3
remuw   rd rs1 rs2 31..25=1 14..12=7 6..2=0x0E 1..0=3

# Not from riscv-opcodes: unimp is the canonical illegal instruction,
# csrrw x0, cycle, x0 (writing the read-only cycle CSR traps), as encoded by
# GNU as and llvm-mc for targets without the C extension.
unimp    31..20=0xC00 19..15=0 14..12=1 11..7=0 6..2=0x1C 1..0=3
"""

# Bit positions (msb, lsb) of each operand field, from riscv-opcodes arg_lut.csv
ARG_LUT = {
    "rd": (11, 7),
    "rs1": (19, 15),
    "rs2": (24, 20),
    "imm12": (31, 20),
    "imm12hi": (31, 25),
    "imm12lo": (11, 7),
    "bimm12hi": (31, 25),
    "bimm12lo": (11, 7),
    "imm20": (31, 12),
    "jimm20": (31, 12),
    "shamtd": (25, 20),
    "shamtw": (24, 20),
}


@dataclass(frozen=True)
class Opcode:
    name: str
    match: int          # the fixed bits of the instruction word
    args: tuple         # operand fields, in riscv-opcodes order


def parse_opcodes(text):
    """Parse riscv-opcodes lines into a dict of mnemonic -> Opcode."""
    table = {}
    for line in text.splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        name, *fields = line.split()
        match = 0
        args = []
        for field in fields:
            if "=" in field:
                bits, value = field.split("=")
                lsb = int(bits.split("..")[-1])
                match |= int(value, 0) << lsb
            else:
                args.append(field)
        table[name] = Opcode(name, match, tuple(args))
    return table


OPCODES = parse_opcodes(RISCV_OPCODES)
