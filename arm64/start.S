.section .text.boot,"ax",%progbits
.global _start
_start:
    msr daifset, #15
    ldr x0, =0x40100000
    mov sp, x0
    bl check_backups
1:  wfi
    b 1b
