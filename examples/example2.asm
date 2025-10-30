    LD  R2, 5(R1)
    LD  R3, 4(R1)
    ADD R2, R3, R4

LOOP:
    LD  R4, 0(R3)
    ADD R0, R0, R4
    ADD R3, R3, 1
    SUB R2, R2, 1
    BEGT R2, R0, LOOP

    HALT