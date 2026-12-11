# Every real RV64IM instruction ggasm supports, with edge-case operands
    .text
    .global start
start:
    # U-type
    lui a0, 0
    lui t6, 0xFFFFF
    auipc s1, 0x12345
    # jumps
    jal ra, fwd
    jal zero, start
    jalr ra, 0(a0)
    jalr x0, -2048(t0)
    jalr t1, 2047(sp)
fwd:
    # branches, forward and backward
    beq a0, a1, fwd
    bne x1, x31, back
    blt s11, t6, fwd
    bge a7, s0, back
    bltu tp, gp, fwd
    bgeu fp, zero, back
back:
    # loads
    lb a0, 0(a1)
    lh a2, -1(a3)
    lw a4, 2047(a5)
    ld a6, -2048(a7)
    lbu t0, 8(sp)
    lhu t1, (sp)
    lwu t2, 16(s0)
    # stores
    sb a0, 1(a1)
    sh a2, -2(a3)
    sw a4, 2047(a5)
    sd a6, -2048(a7)
    sd ra, (sp)
    # immediate arithmetic
    addi sp, sp, -16
    slti a0, a1, -1
    sltiu a0, a1, 2047
    xori a0, a1, -2048
    ori t0, t1, 0x7ff
    andi t2, a0, 0xFF
    slli a0, a1, 0
    slli a0, a1, 63
    srli s2, s3, 32
    srai s4, s5, 63
    addiw a0, a1, -1
    slliw a0, a1, 31
    srliw a0, a1, 1
    sraiw a0, a1, 31
    # register arithmetic
    add a0, a1, a2
    sub a0, a1, a2
    sll a0, a1, a2
    slt a0, a1, a2
    sltu a0, a1, a2
    xor a0, a1, a2
    srl a0, a1, a2
    sra a0, a1, a2
    or a0, a1, a2
    and a0, a1, a2
    addw s6, s7, s8
    subw s9, s10, s11
    sllw t3, t4, t5
    srlw t3, t4, t5
    sraw t3, t4, t5
    # multiply and divide
    mul a0, a1, a2
    mulh a0, a1, a2
    mulhsu a0, a1, a2
    mulhu a0, a1, a2
    div a0, a1, a2
    divu a0, a1, a2
    rem a0, a1, a2
    remu a0, a1, a2
    mulw a0, a1, a2
    divw a0, a1, a2
    divuw a0, a1, a2
    remw a0, a1, a2
    remuw a0, a1, a2
    # system
    ecall
    ebreak
    unimp
