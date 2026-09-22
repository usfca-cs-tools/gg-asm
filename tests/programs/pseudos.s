# Every pseudo-instruction ggasm supports
back:
    nop
    li a0, 0
    li a1, 2047
    li a2, -2048
    li a3, 0xFFFFFFFFFFFFFFFF
    li a4, 0x12345000
    li a5, -0x80000000
    mv a0, a1
    not a0, a1
    neg a0, a1
    negw a0, a1
    sext.w a0, a1
    zext.b a0, a1
    seqz a0, a1
    snez a0, a1
    sltz a0, a1
    sgtz a0, a1
    beqz a0, back
    bnez a0, fwd
    blez a0, back
    bgez a0, fwd
    bltz a0, back
    bgtz a0, fwd
    bgt a0, a1, back
    ble a0, a1, fwd
    bgtu a0, a1, back
    bleu a0, a1, fwd
    j back
    jal fwd
    jr a0
    jalr t0
    call back
    call fwd
    tail back
    tail fwd
    la a0, back
    la t0, fwd
fwd:
    ret
