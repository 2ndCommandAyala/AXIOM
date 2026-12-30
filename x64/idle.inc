; Only for a pending local review with no worker active. The prior user
; dispatch has already established PIC bases 40/48. Keep the slave masked.
%define ASLEEP55 0x11a900
%define PIT55    0x11a904
%define KBD55    0x11a908
%define HALTS55  0x11a90c
sleep55:
    cli
    cmp byte [ROUTED53],0
    jne abort55
    cmp byte [FLOW48],5
    jne abort55
    cmp byte [ASLEEP55],0
    jne abort55
    mov al,0x30
    out 0x43,al
    xor eax,eax
    out 0x40,al
    out 0x40,al                  ; mode 0, 65536 ticks, about 55 ms
    mov al,0xfc
    out 0x21,al
    in al,0x21
    cmp al,0xfc
    jne abort55
    ; Catch a key buffered since listen43. Hardware IRQ1 or, at worst,
    ; the one-shot IRQ0 covers a make/break after this last inspection.
    in al,0x64
    test al,0xc1
    jnz skip55
    mov byte [ASLEEP55],1
    inc dword [HALTS55]
    sti
    hlt
after55:
    cli
    cmp byte [ASLEEP55],0
    jne abort55
    jmp listen43
skip55:
    call timer_stop
    jmp listen43

keyirq55:
    mov dl,2
    jmp wake55
tickirq55:
    mov dl,1
wake55:
    ; Never reinterpret a ring-3 trap as an idle tick. Never return from
    ; an arbitrary kernel interrupt site. Validate the in-service IRQ.
    cli
    cld
%ifdef TEST_BAD_IP55
    inc qword [rsp]
%endif
%ifdef TEST_BAD_IRQ55
    xor dl,3
%endif
%ifdef TEST_BAD_CS55
    mov qword [rsp+8],UCS
%endif
    cmp qword [rsp+8],CODE64
    jne abort55
    cmp qword [rsp],after55
    jne abort55
    cmp byte [ASLEEP55],1
    jne abort55
    mov al,0x0b
    out 0x20,al
    in al,0x20
    cmp al,dl
    jne abort55
    call timer_stop
    mov al,0x20
    out 0x20,al
    cmp dl,2
    je .key
    inc dword [PIT55]
    jmp .finish
.key:
    inc dword [KBD55]
.finish:
    mov byte [ASLEEP55],0
    and qword [rsp+16],~0x200
    iretq
abort55:
    cli
    call timer_stop
    mov esi,wrong55
    jmp stop54
wrong55 db 'STOPPED  /  Invalid idle interrupt. Restart without permission.',0
