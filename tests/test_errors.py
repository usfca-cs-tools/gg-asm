"""Error messages for common mistakes."""

import pytest

from ggasm import AsmError, assemble


def errors(source):
    with pytest.raises(AsmError) as e:
        assemble(source, "test.s")
    return [str(d) for d in e.value.diagnostics]


def test_syntax_error_reports_location():
    assert errors("    addi a0, a0,\n") == ["test.s:1:17: error: unexpected end of line"]


def test_unknown_instruction():
    assert errors("\n  frob a0, a1\n") == ["test.s:2:3: error: unknown instruction 'frob'"]


@pytest.mark.parametrize("source, hint", [
    ("sll t0, a1, 2", "use 'slli'"),
    ("sra t1, t1, 32", "use 'srai'"),
    ("add sp, sp, -16", "use 'addi'"),
])
def test_register_form_with_immediate_suggests_immediate_form(source, hint):
    [message] = errors(source)
    assert "must be a register" in message and hint in message


@pytest.mark.parametrize("source, message", [
    ("addi a0, a0, 2048", "2048 is out of range [-2048, 2047]"),
    ("slli a0, a0, 64", "64 is out of range [0, 63]"),
    ("slliw a0, a0, 32", "32 is out of range [0, 31]"),
    ("lui a0, 0x100000", "1048576 is out of range [0, 1048575]"),
    ("ld a0, 4096(sp)", "4096 is out of range [-2048, 2047]"),
    ("li a0, 0x80000000", "does not fit in 32 bits"),
])
def test_out_of_range(source, message):
    [error] = errors(source)
    assert message in error


def test_labels():
    assert errors("beq a0, a1, nowhere") == ["test.s:1:1: error: undefined label 'nowhere'"]
    assert errors("x:\nx:\n") == ["test.s:2:1: error: label 'x' is already defined"]


def test_operand_kinds():
    assert "must be a memory operand like 8(sp)" in errors("ld a0, sp")[0]
    assert "expects 3 operand(s): add rd, rs1, rs2" in errors("add a0, a1")[0]
    assert "expects 0 operand(s): ret" in errors("ret a0")[0]
    assert "'x32' is not a valid register name" in errors("add x32, a0, a1")[0]


def test_unsupported_directive():
    assert "unsupported directive '.data'" in errors(".data")[0]


def test_all_errors_reported():
    assert len(errors("frob\nadd a0, a1\nbeq a0, a1, nowhere\n")) == 3


def test_errors_across_files_keep_file_order():
    from ggasm import assemble_files
    with pytest.raises(AsmError) as e:
        assemble_files([("b.s", "frob"), ("a.s", "frob")])
    assert [d.filename for d in e.value.diagnostics] == ["b.s", "a.s"]
