/* Syntax features: comments, labels, literals
   This block comment spans
   several lines. */
    .globl main

main:   addi a0, zero, 'A'      # label and instruction on one line
    addi a1, zero, '\n'
    addi a2, zero, '\t'
    addi a3, zero, '\\'
    addi a4, zero, '\''
    addi a5, zero, 0b1010
    addi a6, zero, -0x20
    addi a7, zero, 0X7F
    ADDI t0, t0, 1              # upper case mnemonic

label_only:
/* a comment */ addi t1, t1, 1  /* trailing block comment */
    bne t0, t1, label_only
    ret
