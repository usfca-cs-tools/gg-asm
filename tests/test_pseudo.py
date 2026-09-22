"""Pseudo-instructions whose expansion is ggasm's own choice, checked by
comparing against the real instructions they should expand to."""

import pytest

from ggasm import assemble


def words(source):
    return assemble(source).words


@pytest.mark.parametrize("pseudo, real", [
    # li: addi for 12-bit values, otherwise lui + addiw
    ("li a0, 2047", "addi a0, zero, 2047"),
    ("li a0, -2048", "addi a0, zero, -2048"),
    ("li a0, 2048", "lui a0, 1\naddiw a0, a0, -2048"),
    ("li a0, 0x12345678", "lui a0, 0x12345\naddiw a0, a0, 0x678"),
    ("li a0, 0x12345800", "lui a0, 0x12346\naddiw a0, a0, -2048"),
    ("li a0, 0x7FFFFFFF", "lui a0, 0x80000\naddiw a0, a0, -1"),
    ("li a0, -0x80000000", "lui a0, 0x80000"),
    ("li a0, -2049", "lui a0, 0xFFFFF\naddiw a0, a0, 2047"),
    ("li a0, 0xFFFFFFFFFFFFFFFF", "addi a0, zero, -1"),
    ("li a0, 0xFFFFFFFFFFFFF800", "addi a0, zero, -2048"),
    # C-style character escapes
    ("li a0, '\\0'", "addi a0, zero, 0"),
    ("li a0, '\\t'", "addi a0, zero, 9"),
    ("li a0, '\"'", "addi a0, zero, 34"),
])
def test_expansion(pseudo, real):
    assert words(pseudo) == words(real)


@pytest.mark.parametrize("value", [
    0, 1, -1, 2047, -2048, 2048, -2049, 0x12345678, -0x12345678,
    0x7FFFF7FF, 0x7FFFF800, 0x7FFFFFFF, -0x80000000, 0xFFF, 0x1000,
])
def test_li_value(value):
    """Simulate the expansion of li to check that it produces the value."""
    regs = {10: 0}
    for word in words(f"li a0, {value}"):
        opcode, funct3 = word & 0x7F, (word >> 12) & 7
        imm12 = ((word >> 20) ^ 0x800) - 0x800
        if opcode == 0x37:                                  # lui
            regs[10] = sign_extend((word >> 12) << 12, 32)
        elif opcode == 0x13 and funct3 == 0:                # addi from zero
            regs[10] = imm12
        elif opcode == 0x1B and funct3 == 0:                # addiw
            regs[10] = sign_extend((regs[10] + imm12) & 0xFFFFFFFF, 32)
        else:
            raise AssertionError(f"unexpected instruction {word:08x}")
    assert regs[10] == value


def sign_extend(value, width):
    return value - (1 << width) if value & (1 << (width - 1)) else value
