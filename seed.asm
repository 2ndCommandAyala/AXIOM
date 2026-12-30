; AXIOM seed 1: legacy x86 BIOS floppy, 16-bit real mode.
; Sector one loads sectors 2..16 on the same track; no disk writes.
bits 16
org 0x7c00
    jmp 0:start
start:
    cli
    xor ax, ax
    mov ss, ax
    mov sp, 0x7c00
    mov ds, ax
    mov es, ax
    cld
    sti
    mov bx, 0x7e00
%ifdef LAB_JOURNAL
    mov ax, 0x0211     ; 18 sectors including boot, end just below 0xa000
%else
    mov ax, 0x020f
%endif
    mov cx, 2
    xor dh, dh
    int 0x13
    jc failed
    jmp main
failed:
    mov ax, 0x0e45
    int 0x10
    cli
    hlt
    jmp failed
times 510-($-$$) db 0
dw 0xaa55

; COM1 115200 8N1. The interpreter uses no BIOS services.
main:
    cli
    cld
    xor ax, ax
    mov ds, ax
    mov es, ax
%ifdef RECOVERY_CONSOLE
    cmp word [0x400], 0x3f8
    jne journal_boot
%endif
    mov dx, 0x3fb
    mov al, 0x80
    out dx, al
    mov dx, 0x3f8
    mov al, 1
    out dx, al
    inc dx
    xor al, al
    out dx, al
    mov dx, 0x3fb
    mov al, 3
    out dx, al
%ifdef LAB_JOURNAL
    jmp journal_boot
boot_ready:
%endif
%ifdef RECOVERY_CONSOLE
    mov byte [input_source], 0
%endif
    mov si, banner
    call puts
repl:
    mov sp, 0x7c00
    call dashboard
    mov si, prompt
    call puts
    mov di, line
%ifdef RECOVERY_CONSOLE
    mov byte [input_source], 0
%endif
.read:
    call getc
    cmp al, 10
    je .done
    cmp al, 13
    je .done
%ifdef RECOVERY_CONSOLE
    cmp al, 8
    jne .ascii
    cmp di, line
    je .read
    dec di
    jmp .echo
.ascii:
%endif
    cmp al, 32
    jb .drop
    cmp al, 126
    ja .drop
    cmp di, line+127
    jae .drop
    stosb
%ifdef RECOVERY_CONSOLE
.echo:
    mov byte [di], 0
    call echo_line
%endif
    jmp .read
.drop:
    call getc
    cmp al, 10
    je error
    cmp al, 13
    jne .drop
    jmp error
.done:
    xor al, al
    stosb
    mov si, line
    call spaces
    test al, al
    jz repl
    mov bx, si
    cmp al, '('
    jne expression
    inc si
    call spaces
    call find_form
    jne expression
    jmp word [bp+2]
expression:
    mov si, bx
    mov di, scratch
    mov byte [in_body], 0
    call compile
    call finish
    mov si, scratch
    call run
    pop ax
    call decimal
    jmp repl
undo:
    call close
    call endline
    mov ax, [prior]
    test ax, ax
    jz error
    mov [active], ax
    mov word [prior], 0
    mov si, restored
    jmp report
define:
    call spaces
    mov di, candidate
.name:
    cmp al, 'a'
    jb .named
    cmp al, 'z'
    ja .named
    cmp di, candidate+12
    jae error
    stosb
    inc si
    mov al, [si]
    jmp .name
.named:
    cmp di, candidate
    je error
    mov byte [di], 0
    push si
    mov si, candidate
    call find_form
    je error
    mov di, kw_x
    call match
    je error
    pop si
    call spaces
    cmp al, '('
    jne error
    inc si
    call spaces
    mov di, kw_x
    call match
    jne error
    call close
    mov di, candidate+16
    mov byte [in_body], 1
    call compile
    call close
    call finish
    ; Publish only after parsing the entire line. The older inactive
    ; slot can now be reused. Execution is single-threaded.
    mov di, slot_a
    cmp di, [active]
    jne .swap
    mov di, slot_b
.swap:
    mov ax, [active]
    mov [prior], ax
    mov [active], di
    mov si, candidate
    mov cx, 416
    rep movsb
    mov si, installed
    jmp report
error:
%ifdef LAB_JOURNAL
    cmp byte [recovering], 0
    jne replay_failed
%endif
    ; No syntax/transport error may leave an approvable stale proposal.
    call discard_trial
    mov si, bad
report:
    call puts
    jmp repl

; Advance SI only if DI names a complete matching token. Return ZF.
match:
    push si
.next:
    mov al, [di]
    test al, al
    jz .boundary
    cmp al, [si]
    jne .no
    inc di
    inc si
    jmp .next
.boundary:
    call boundary
    jne .no
    pop di
    ret
.no:
    pop si
    ret
boundary:
    mov al, [si]
    test al, al
    jz .ok
    cmp al, ' '
    je .ok
    cmp al, '('
    je .ok
    cmp al, ')'
.ok:
    ret
spaces:
    mov al, [si]
    cmp al, ' '
    jne .end
    inc si
    jmp spaces
.end:
    ret
close:
    call spaces
    cmp al, ')'
    jne error
    inc si
    ret
finish:
    xor al, al
    stosb
endline:
    call spaces
    test al, al
    jnz error
    ret

; Compile bounded S-expressions into postfix bytecode, never executable RAM.
; At most three bytes emitted per input character + terminator (382 bytes).
compile:
    call spaces
    cmp al, '('
    je compile_list
    cmp al, 'x'
    je .arg
    call number
    mov al, '#'
    stosb
    mov ax, bx
    stosw
    ret
.arg:
    cmp byte [in_body], 0
    je error
    inc si
    call boundary
    jne error
    mov al, 'x'
    stosb
    ret

; Scratch expressions wrap. Guarded numbers cannot silently truncate.
number:
    xor bx, bx
.digit:
    sub al, '0'
    cmp al, 9
    ja error
    xor ah, ah
    cmp byte [in_body], 2
    jne .accumulate
    cmp bx, 6553
    ja error
    jb .accumulate
    cmp al, 5
    ja error
.accumulate:
    imul bx, bx, 10
    add bx, ax
    inc si
    call boundary
    jne .digit
    ret

compile_list:
    inc si
    call spaces
    cmp al, '+'
    je .binary
    cmp al, '-'
    je .binary
    cmp al, '*'
    je .binary
    cmp byte [in_body], 0
    jne error
    cmp word [active], 0
    je error
    push di
    mov di, [active]
    call match
    pop di
    jne error
    call compile
    call close
    mov al, '@'
    stosb
    ret
.binary:
    inc si
    push ax
    call boundary
    jne error
    call compile
    call compile
    call close
    pop ax
    stosb
    ret

; Push one result under the return address. No calls inside function
; bodies, so BP can preserve the outer instruction cursor.
run:
    pop dx
.next:
    lodsb
    test al, al
    jz .return
    cmp al, '#'
    je .literal
    cmp al, 'x'
    je .variable
    cmp al, '@'
    je .apply
    pop bx
    pop cx
    cmp al, '+'
    je .add
    cmp al, '-'
    je .sub
    push dx
    mov ax, cx
    mul bx
    mov cx, ax
    pop dx
    jmp .check
.add:
    add cx, bx
    jmp .check
.sub:
    sub cx, bx
.check:
    ; MOV, POP and JMP preserve CF from unsigned MUL / ADD / SUB.
    jnc .result
    cmp byte [in_body], 2
    je arithmetic_fault
.result:
    push cx
    jmp .next
.literal:
    lodsw
    push ax
    jmp .next
.variable:
    push di
    jmp .next
.apply:
    pop di
    mov bp, si
    mov si, [active]
    add si, 16
    push dx
    call run
    pop ax
    pop dx
    push ax
    mov si, bp
    jmp .next
.return:
    push dx
    ret
decimal:
    xor dx, dx
    mov bx, 10
    div bx
    push dx
    test ax, ax
    jz .digit
    call decimal
.digit:
    pop ax
    add al, '0'
    jmp putc
puts:
    lodsb
    test al, al
    jz .end
    call putc
    jmp puts
.end:
    ret
putc:
    cmp byte [screen], 0
    jne screen_char
%ifdef RECOVERY_CONSOLE
    cmp word [0x400], 0x3f8
    je .serial
    ret
.serial:
%endif
    push ax
    mov dx, 0x3fd
.wait:
    in al, dx
    test al, 32
    jz .wait
    pop ax
    mov dx, 0x3f8
    out dx, al
    ret
getc:
%ifdef RECOVERY_CONSOLE
    jmp input_char
%else
    mov dx, 0x3fd
.wait:
    in al, dx
    test al, 1
    jz .wait
    mov dx, 0x3f8
    in al, dx
    ret

%endif
%include "guard.inc"
%include "screen.inc"

%ifdef LAB_JOURNAL
%include "journal.inc"
%ifdef RECOVERY_CONSOLE
%include "console.inc"
banner db 'AXIOM seed 3 / read only',0
%else
banner db 'AXIOM seed 2 / journal lab',0
%endif
%else
banner db 'AXIOM seed 1 / x86 serial',0
%endif
prompt db 13,10,'> ',0
bad db 'ERR',0
restored db 'RESTORED',0
installed db 'OK',0
kw_def db 'defun',0
kw_undo db 'rollback',0
kw_x db 'x',0
active dw 0
prior dw 0
in_body db 0
line times 128 db 0
scratch times 400 db 0
candidate times 416 db 0
slot_a times 416 db 0
slot_b times 416 db 0
%ifdef LAB_JOURNAL
times 18*512-($-$$) db 0
%else
times 16*512-($-$$) db 0
%endif
times 1474560-($-$$) db 0
