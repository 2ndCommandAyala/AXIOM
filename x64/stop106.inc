; At launch_user the supervisor is in control, IF clear, preflight
; not yet armed. A pending byte never becomes a grant on the next desk.
; No polling in a worker; the PIT still owns a running invocation.
    in al,0x64
    test al,1
    jz .clear106
    mov ah,al
    in al,0x60
    mov [0x1002b4],ax            ; raw first byte and status
    mov edx,[0x1002b0]
    mov [0x1002b8],edx           ; number dispatched when stop observed
    mov ecx,2                    ; classify privately before publishing
    test ah,0xe0
    jnz .stop106
    cmp al,0x44                  ; set-1 F10 make
    jne .stop106
    dec ecx
.stop106:
    mov [0x1002bc],ecx           ; one aligned store: never revise a visible cause
    call revoke_user
    call obs_clear
    jmp desk_halt
.clear106:
