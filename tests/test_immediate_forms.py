"""Register instructions given an immediate, such as `sll t0, a1, 2`, are
assembled as the matching immediate instruction, as GNU as and llvm-mc do."""

import pytest

from ggasm import AsmError, assemble
from ggasm.assembler import IMMEDIATE_FORMS
from ggasm.opcodes import OPCODES


def words(source):
    return assemble(source).words


def errors(source):
    with pytest.raises(AsmError) as e:
        assemble(source, "test.s")
    return [str(d) for d in e.value.diagnostics]


@pytest.mark.parametrize("register_form, immediate_form", sorted(IMMEDIATE_FORMS.items()))
def test_assembles_as_immediate_form(register_form, immediate_form):
    assert words(f"{register_form} a0, a1, 3") == words(f"{immediate_form} a0, a1, 3")


def test_every_immediate_form_is_a_real_instruction():
    for register_form, immediate_form in IMMEDIATE_FORMS.items():
        assert OPCODES[register_form].args == ("rd", "rs1", "rs2")
        assert immediate_form in OPCODES


R_TYPE_FIXED_BITS = 0xFE00707F         # funct7, funct3 and opcode


@pytest.mark.parametrize("register_form", sorted(IMMEDIATE_FORMS))
def test_register_operand_keeps_register_form(register_form):
    [word] = words(f"{register_form} a0, a1, a2")
    assert word & R_TYPE_FIXED_BITS == OPCODES[register_form].match


def test_listing_keeps_source_text():
    [(address, word, stmt)] = assemble("sll t0, a1, 2").listing
    assert stmt.text == "sll t0, a1, 2"


@pytest.mark.parametrize("source, message", [
    ("add a0, a0, 2048", "2048 is out of range [-2048, 2047]"),
    ("add a0, a0, -2049", "-2049 is out of range [-2048, 2047]"),
    ("sll a0, a0, 64", "64 is out of range [0, 63]"),
    ("sllw a0, a0, 32", "32 is out of range [0, 31]"),
    ("sra a0, a0, -1", "-1 is out of range [0, 63]"),
])
def test_immediate_out_of_range(source, message):
    [error] = errors(source)
    assert message in error


@pytest.mark.parametrize("source", [
    "sub a0, a0, 1", "subw a0, a0, 1", "mul a0, a0, 2", "div a0, a0, 2", "remw a0, a0, 2",
])
def test_no_immediate_form_is_an_error(source):
    """llvm-mc rejects these too: there is no subi, muli, ..."""
    [error] = errors(source)
    assert "operand 3 of" in error and "must be a register, not" in error
