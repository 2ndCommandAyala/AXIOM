; Recipient only. Validate a proposed or persisted item against the
; full terminal source. Pin the first candidate before preview; a
; cancelled preview on an empty pair is not a durable reservation.
; RDI = request, RSI = descriptor. Does not rely on the wire checksum.
bind62:
    push rbp
    mov rbp,rsp
    and rsp,-16
    sub rsp,16
    mov [rsp],rsi
    call descriptor62
    test eax,eax
    jz bad50
    mov rsi,[rsp]
    mov rsp,rbp
    pop rbp
    mov edi,JOBS62
    mov ecx,8
    cmp byte [rdi],0
    je .first
    repe cmpsq
    jne bad50
    ret
.first:
    rep movsq
    ret
descriptor62:
    incbin 'build/descriptor62.bin'
