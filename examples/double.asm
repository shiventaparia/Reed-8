; Add the input to itself modulo 256. The carry flag records overflow.
LD 0xff
ST 0
ADDM 0
ST 0xff
HALT
