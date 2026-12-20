; Sum input + ... + 1 modulo 256. RAM[0] = counter, RAM[1] = total.
        LDI 0
        ST 1
        LD 0xff
loop:   JZ done
        ST 0
        ADDM 1
        ST 1
        LD 0
        SUB 1
        JMP loop
done:   LD 1
        ST 0xff
        HALT
