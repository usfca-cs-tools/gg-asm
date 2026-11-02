# Register instructions written with an immediate operand, which GNU as and
# llvm-mc assemble as the matching immediate instruction (add -> addi, ...)
    .globl main

main:
    add sp, sp, -56
    add a0, a0, 2047
    add a1, a1, -2048
    slt t0, a0, -1
    sltu t1, a1, 1
    xor t2, t2, -1
    or a2, a2, 0xFF
    and a3, a3, 0x7F0
    sll t0, a1, 2
    sll t1, t1, 63
    srl t2, t2, 1
    sra t1, t1, 32
    addw a0, a0, 1
    addw a1, a1, -2048
    sllw a2, a2, 31
    srlw a3, a3, 0
    sraw a4, a4, 16

    add t0, t0, t1              # register forms are unchanged
    sll t0, t0, t1
    sraw t0, t0, t1
    add sp, sp, 56
    ret
