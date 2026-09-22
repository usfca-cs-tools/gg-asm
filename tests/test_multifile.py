"""Several files assembled into one program: each file's labels are private
unless declared .global."""

import pytest

from ggasm import AsmError, assemble, assemble_files

MAIN = """
    .global main
main:
    call helper
loop:
    j loop
"""

HELPER = """
    .global helper
helper:
    beqz a0, loop       # this file's own loop, not main.s's
    addi a0, a0, -1
loop:
    ret
"""


def test_global_labels_are_shared_and_local_labels_are_private():
    program = assemble_files([("main.s", MAIN), ("helper.s", HELPER)])
    assert program.globals == {"main": 0, "helper": 12}
    assert program.labels == {"main.s": {"main": 0, "loop": 8},
                              "helper.s": {"helper": 12, "loop": 20}}
    # beqz at 12 branches to helper.s's loop at 20, not main.s's loop at 8
    assert program.words[3] == assemble("beqz a0, x\nnop\nx:\n").words[0]


def test_same_as_one_file_when_labels_do_not_collide():
    program = assemble_files([("main.s", "call helper\nret\n"),
                              ("helper.s", ".global helper\nhelper:\nret\n")])
    assert program.words == assemble("call helper\nret\nhelper:\nret\n").words


def errors(files):
    with pytest.raises(AsmError) as e:
        assemble_files(files)
    return [str(d) for d in e.value.diagnostics]


def test_private_label_used_from_another_file():
    assert errors([("main.s", "call helper\n"), ("helper.s", "helper:\nret\n")]) == [
        "main.s:1:1: error: label 'helper' is defined in helper.s but not declared .global there"]


def test_global_defined_twice():
    assert errors([("a.s", ".global f\nf:\nret\n"), ("b.s", ".global f\nf:\nret\n")]) == [
        "b.s:1:2: error: global label 'f' is defined in more than one file"]
