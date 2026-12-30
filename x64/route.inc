; Seed 53. The mode byte lives outside the wire buffers on the protected
; link page. It is reset on every boot, never restored from either drive.
%define ROUTED53 0x11afff
boot53:
    xor eax,eax
    mov edi,LOG50
    mov ecx,512
    rep stosq
    call boot45
    ; Before the eighth result there can be no matching sender receipt.
    ; With a zero notice count read50 refuses even an unsealed receipt.
    cmp byte [PC49],16
    je .full
    call read50
.full:
    ret

enter53:
    cmp dword [DONE44],16
    jne listen43
    cmp word [PC49],0x1010
    jne listen43
    cmp byte [MODE],0
    jne listen43
    cmp byte [LOOSE49],0
    jne bad50
    call recheck46
    jc bad50
    call same49
    ; Never reload a different history as the source after review.
    ; source50 derives a fixed sequence of at most 32 notices in RAM.
    call source50
    call read50
    call stable50
    call uart50
    call reset50
    mov byte [ROUTED53],1
    mov esi,idle50
    jmp show50
%ifdef DUE_LAB
%include "x64/due.inc"
%endif
