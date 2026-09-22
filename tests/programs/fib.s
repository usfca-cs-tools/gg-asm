# A complete recursive function in the style of the course labs.
# fib(n): a0 = n, returns fib(n) in a0
    .global fib
fib:
    li t0, 1
    ble a0, t0, base_case       # fib(0) = 0, fib(1) = 1

    addi sp, sp, -32            # save ra, n and fib(n - 1)
    sd ra, 0(sp)
    sd a0, 8(sp)

    addi a0, a0, -1
    call fib                    # fib(n - 1)
    sd a0, 16(sp)

    ld a0, 8(sp)
    addi a0, a0, -2
    call fib                    # fib(n - 2)

    ld t1, 16(sp)
    add a0, a0, t1              # fib(n - 1) + fib(n - 2)
    ld ra, 0(sp)
    addi sp, sp, 32
base_case:
    ret
