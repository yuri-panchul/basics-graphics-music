# li pseudo-instruction

        li      t0, 0x123
        li      t1, 0x12345678
        li      t2, 0x12345000
        li      t3, -0x123
        li      t4, 0x00213d05

# RISC-V fibonacci program
#
# Stanislav Zhelnio, 2020
# Amended by Yuri Panchul, 2024
# changed by Alexey Fedorov, 2026

fibonacci:

        mv      a0, zero
        li      t0, 1

loop:   add     t1, a0, t0
        mv      a0, t0
        mv      t0, t1
        bne     t4, a0 loop
loop1:  beqz    zero,  loop1

# RISC-V factorial program
# Uncomment it when necessary

# factorial:
#
#         li      a0, 1
#         li      t0, 2
#
# loop:   mul     a0, a0, t0
#         addi    t0, t0, 1
#         b       loop
