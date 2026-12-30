; AXIOM Seed 4. Read-only legacy BIOS boot experiment. QEMU only.
; Firmware places sector 1 at 7c00. Skip padding sector 2; load 3..18 at 8000.
bits 16
org 0x7c00
    jmp 0:start
start:
    cli
    cld
    xor ax,ax
    mov ds,ax
    mov es,ax
    mov ss,ax
    mov sp,0x7c00
    sti
    int 0x12
    cmp ax,128                 ; require 128 KiB conventional memory
    jb disk_stop
    mov ax,0x0210
    mov bx,0x8000
    mov cx,3
    xor dh,dh
    int 0x13
    jc disk_stop
%ifdef ARRIVAL80
    ; Head 1 sectors 1..16, kernel extension at 10000..11fff.
    mov ax,0x1000
    mov es,ax
    xor bx,bx
    mov ax,0x0210
    mov cx,1
    mov dx,0x0100
    int 0x13
    jc disk_stop
%ifdef JOURNAL82
    ; Cylinder one, head zero, 16 sectors of supervisor-only code.
    mov ax,0x1200
    mov es,ax
    xor bx,bx
    mov ax,0x0210
    mov cx,0x0101
    xor dx,dx
    int 0x13
    jc disk_stop
%endif
    xor ax,ax
    mov es,ax
%endif
%ifdef RECONCILE61
    mov ax,0x1000
    mov es,ax
    xor bx,bx
    mov ax,0x0210
    mov cx,1
    mov dx,0x0100
    int 0x13
    jc disk_stop
    xor ax,ax
    mov es,ax
%endif
%ifdef VAULT_LAB
    ; Cylinder 1 head 0, sectors 1..6. Image offset 4800 -> c400.
    mov ax,0x0206
    mov bx,0xc400
    mov cx,0x0101
    xor dx,dx
    int 0x13
    jc disk_stop
%endif
%ifdef LISP_LAB
    ; Cylinder 0, head 1, sectors 1..8: A bytecode and B source only.
%ifdef SELECT_LAB
    mov ax,0x0212              ; plus qualified data and display text
%else
    mov ax,0x0208
%endif
    mov bx,0xc000
    mov cx,1
    mov dx,0x0100
    int 0x13
    jc disk_stop
%endif
%ifdef NOTE66
    ; Separate 8 KiB supervisor at cylinder 1 head 0, not program data.
    mov ax,0x1000
    mov es,ax
    xor bx,bx
    mov ax,0x0210
    mov cx,0x0101
    xor dx,dx
    int 0x13
    jc disk_stop
%ifdef HISTORY71
    ; Cylinder 1 head 1, sectors 1..8, image 6c00 -> supervisor 12000.
    mov ax,0x1200
    mov es,ax
    xor bx,bx
%ifdef SHIFT76
    mov ax,0x0210              ; 16 sectors: second pair of RX pages
%else
    mov ax,0x0208
%endif
    mov cx,0x0101
    mov dx,0x0100
    int 0x13
    jc disk_stop
%endif
    xor ax,ax
    mov es,ax
%endif
%ifdef KEEP_LAB
    ; Cylinder 1 head 0 -> one or two dedicated supervisor RX pages.
    mov ax,0x1000
    mov es,ax
    xor bx,bx
%ifdef INBOX_LAB
    mov ax,0x0210
%else
    mov ax,0x0208
%endif
    mov cx,0x0101
    xor dx,dx
    int 0x13
    jc disk_stop
%ifdef FLOW_LAB
    ; Cylinder 1 head 1 sectors 1..8. One supervisor integration page.
    mov ax,0x1200
    mov es,ax
    xor bx,bx
%ifdef LEDGER_LAB
    mov ax,0x0210               ; include the recovery page at 0x13000
    mov cx,0x0101
    mov dx,0x0100
%else
    mov ax,0x0208
    mov cx,0x0101
    mov dx,0x0100
%endif
    int 0x13
    jc disk_stop
%endif
%ifdef LINK_LAB
    ; Cylinder 2 head 0, sectors 1..16, no track crossing.
    mov ax,0x1400
    mov es,ax
    xor bx,bx
    mov ax,0x0210
    mov cx,0x0201
    xor dx,dx
    int 0x13
    jc disk_stop
%endif
    xor ax,ax
    mov es,ax
%endif
    jmp 0:entry
disk_stop:
    mov ax,0x0e45
    int 0x10
    cli
    hlt
    jmp disk_stop
times 510-($-$$) db 0
dw 0xaa55
; Pad the first sector in memory by loading from sector 3.
times 512 db 0
; physical memory: 1000..4fff paging, 5000..55ff E820, 7000..7bff
; bootstrap stack, 8000..9fff RX, a000..afff IDT, 1f000..1ffff stack.
%ifdef RETRY_TASK
%define AUDIT 0x100f00
%define SELECTED AUDIT
%define ATTEMPTS (AUDIT+4)
%define WINNER (AUDIT+8)
%define ARMS (AUDIT+12)
%endif
%define MAP 0x5000
%define PML4 0x1000
%define PT 0x4000
%define IDT_BASE 0xa000
%define GDT_COPY 0xb000
%define TSS 0xb100
%define IST_END 0x1d000
%define TSS_SEL 0x20
%define STACK_TOP 0x20000
%define DATA 0x10
%define CODE64 0x18
%define EFER 0xc0000080

entry:
    cli
    xor ax,ax
    mov ds,ax
    mov es,ax
    cld
%ifdef DESK_LAB
    mov ax,3
    int 0x10
    mov ax,0x0100
    mov cx,0x2000              ; software caret
    int 0x10
    cli
    cld
    xor ax,ax
    mov ds,ax
    mov es,ax
    cmp byte [0x449],3
    jne disk_stop
    cmp word [0x44a],80
    jne disk_stop
    cmp byte [0x462],0
    jne disk_stop
    cmp word [0x463],0x3d4
    jne disk_stop
%else
    mov dx,0x3fb
    mov al,0x80
    out dx,al
    mov dx,0x3f8
    mov al,1
    out dx,al
    inc dx
    xor al,al
    out dx,al
    mov dx,0x3fb
    mov al,3
    out dx,al
%endif
    mov si,hello
    call tx16

    ; Detect CPUID by testing EFLAGS.ID. Restore old flags.
    pushfd
    pop eax
    mov ebx,eax
    xor eax,1<<21
    push eax
    popfd
    pushfd
    pop eax
    push ebx
    popfd
    xor eax,ebx
    mov si,no_cpu
    test eax,1<<21
    jz stop16
    xor eax,eax
    cpuid
    cmp eax,1
    jb stop16
    mov eax,1
    cpuid
    mov si,no_pae
    and edx,(1<<5)|(1<<6)
    cmp edx,(1<<5)|(1<<6)
    jne stop16
    mov eax,0x80000000
    cpuid
    mov si,no_lm
    cmp eax,0x80000001
    jb stop16
    mov eax,0x80000001
    cpuid
    test edx,1<<29
    jz stop16
    mov si,no_nx
    test edx,1<<20
    jz stop16
    mov si,cpu_ok
    call tx16

    ; Bounded E820 collection. Extension bit 0 clear means disabled.
    mov di,MAP
    xor ebx,ebx
    xor bp,bp
.next:
    cmp bp,64
    jae bad_map
    mov eax,0xe820
    mov edx,0x534d4150
    mov ecx,24
    mov dword [di+20],1
    push bp
    push di
    sti
    int 0x15
    cli
    pop di
    pop bp
    jc bad_map
    cmp eax,0x534d4150
    jne bad_map
    cmp ecx,20
    je .legacy
    cmp ecx,24
    jne bad_map
    jmp .accepted
.legacy:
    mov dword [di+20],1
.accepted:
    add di,24
    inc bp
    test ebx,ebx
    jnz .next
    mov [map_count],bp
%ifdef TEST_CONFLICT
    cmp bp,64
    jae bad_map
    mov dword [di],0x100000
    mov dword [di+4],0
    mov dword [di+8],4096
    mov dword [di+12],0
    mov dword [di+16],2
    mov dword [di+20],1
    inc word [map_count]
%endif
%ifdef TEST_WRAP
    mov dword [MAP],0xfffffff0
    mov dword [MAP+4],0xffffffff
    mov dword [MAP+8],4096
    mov dword [MAP+12],0
%endif
    mov ebx,0x1000
    mov ebp,STACK_TOP
    call require_ram
    mov ebx,0x100000
    mov ebp,0x200000
    call require_ram
    mov si,map_ok
    call tx16

%ifdef BUNDLE_TASK
%ifdef RETRY_TASK
    ; Cylinder 0, head 1, sectors 1..16 -> extension and prior source.
    mov ax,0x1000
    mov es,ax
    xor di,di
    mov ax,0xa5a5
    mov cx,4096
    rep stosw
    xor bx,bx
    mov ax,0x0210
    mov cx,1
    mov dx,0x0100
    sti
    int 0x13
    cli
    jc bundle_io_error
    cld
%endif
    ; QEMU floppy 0 only. Poison a checked RAM window before reading
    ; cylinder 1 heads 0 and 1. No BIOS transaction crosses a track.
    xor ax,ax
    mov es,ax
    mov ax,0xa5a5
    mov di,0xc000
%ifdef MODULE_TASK
    mov cx,8192
%else
    mov cx,6144
%endif
    rep stosw
    mov bx,0xc000
    mov ax,0x0210
%ifdef TEST_BUNDLE_SHORT
    dec ax
%endif
    mov cx,0x0103               ; LBA 38..53, then 54..61 on head 1
    xor dx,dx
    sti
    int 0x13
    cli
    jc bundle_io_error
    xor ax,ax
    mov es,ax
    mov bx,0xe000
%ifdef MODULE_TASK
    mov ax,0x0210               ; LBA 54..69: VM plus source, end at ffff
%ifdef TEST_MODULE_SHORT
    dec ax
%endif
%else
    mov ax,0x0208
%endif
    mov cx,0x0101
    mov dx,0x0100
%ifdef TEST_BUNDLE_IO
    mov cl,0                    ; invalid sector forces BIOS carry
%endif
    sti
    int 0x13
    cli
    jc bundle_io_error
    cld
%endif
    ; Fast A20 enable, verify the two validated RAM locations don't alias.
    in al,0x92
    and al,0xfe
    or al,2
    out 0x92,al
    mov ax,0xffff
    mov es,ax
    mov al,[0x1000]
    mov ah,[es:0x1010]
    mov byte [0x1000],0
    mov byte [es:0x1010],0xff
    cmp byte [0x1000],0
    mov [es:0x1010],ah
    mov [0x1000],al
    mov si,no_a20
    jne stop16
    xor ax,ax
    mov es,ax
    lgdt [gdtr]
    mov eax,cr0
    or eax,1
    mov cr0,eax
    jmp 0x08:protected

; Require one ordinary RAM descriptor spanning [EBX,EBP) with no
; overlapping non-RAM entries. Reject 64-bit wrap even outside our range.
require_ram:
    mov cx,[map_count]
    mov di,MAP
    xor si,si
.loop:
    test byte [di+20],1
    jz .advance
    mov eax,[di+8]
    mov edx,[di+12]
    test eax,eax
    jnz .sum
    test edx,edx
    jz .advance
.sum:
    add eax,[di]
    adc edx,[di+4]
    jc bad_map
    cmp dword [di+4],0
    jne .advance
    cmp dword [di],ebp
    jae .advance
    test edx,edx
    jnz .overlap
    cmp eax,ebx
    jbe .advance
.overlap:
    cmp dword [di+16],1
    jne bad_map
    cmp dword [di],ebx
    ja .advance
    test edx,edx
    jnz .found
    cmp eax,ebp
    jb .advance
.found:
    mov si,1
.advance:
    add di,24
    loop .loop
    test si,si
    jz bad_map
    ret
%ifdef BUNDLE_TASK
bundle_io_error:
    mov si,no_components
    jmp stop16
no_components db 'HALT COMPONENT_IO',13,10,0
%endif
bad_map:
    mov si,no_ram
stop16:
    call tx16
    cli
.hang:
    hlt
    jmp .hang
tx16:
%ifdef DESK_LAB
    ret
%else
    lodsb
    test al,al
    jz .done
    mov ah,al
    mov dx,0x3fd
.wait:
    in al,dx
    test al,32
    jz .wait
    mov al,ah
    mov dx,0x3f8
    out dx,al
    jmp tx16
.done:
    ret
%endif
%ifdef USER_TASK
%ifdef TIMER_TASK
%ifdef MAIL_TASK
%ifdef RULE_TASK
%ifdef REVIEW_TASK
%ifdef SWITCH_TASK
%ifdef VAULT_LAB
hello db 'AXIOM 11 / BIOS',13,10,0
%else
hello db 'AXIOM 10 / BIOS',13,10,0
%endif
%else
hello db 'AXIOM 09 / BIOS',13,10,0
%endif
%else
%ifdef DUAL_TASK
%ifdef SPLIT_TASK
%ifdef RETRY_TASK
hello db 'AXIOM 24 / BIOS',13,10,0
%elifdef MODULE_TASK
hello db 'AXIOM 23 / BIOS',13,10,0
%elifdef ORDER_TASK
hello db 'AXIOM 22 / BIOS',13,10,0
%elifdef CURSOR_TASK
hello db 'AXIOM 21 / BIOS',13,10,0
%elifdef READER_TASK
hello db 'AXIOM 20 / BIOS',13,10,0
%elifdef NESTED_TASK
hello db 'AXIOM 19 / BIOS',13,10,0
%elifdef TRANSLATE_TASK
hello db 'AXIOM 18 / BIOS',13,10,0
%elifdef GENERATE_TASK
hello db 'AXIOM 17 / BIOS',13,10,0
%elifdef BUNDLE_TASK
hello db 'AXIOM 16 / BIOS',13,10,0
%elifdef BIND_TASK
hello db 'AXIOM 15 / BIOS',13,10,0
%elifdef BRANCH_TASK
hello db 'AXIOM 14 / BIOS',13,10,0
%else
hello db 'AXIOM 13 / BIOS',13,10,0
%endif
%else
hello db 'AXIOM 12 / BIOS',13,10,0
%endif
%else
hello db 'AXIOM 08 / BIOS',13,10,0
%endif
%endif
%else
hello db 'AXIOM 07 / BIOS',13,10,0
%endif
%else
%ifdef WINDOW_LAB
hello db 'AXIOM 42 / BIOS',13,10,0
%elifdef LISP_LAB
hello db 'AXIOM 40 / BIOS',13,10,0
%elifdef MOTION_LAB
hello db 'AXIOM 38 / BIOS',13,10,0
%elifdef PROGRESS_LAB
hello db 'AXIOM 37 / BIOS',13,10,0
%elifdef PAUSE_LAB
hello db 'AXIOM 34 / BIOS',13,10,0
%elifdef RANK_LAB
hello db 'AXIOM 33 / BIOS',13,10,0
%elifdef WITNESS_LAB
hello db 'AXIOM 32 / BIOS',13,10,0
%elifdef STREAM_LAB
hello db 'AXIOM 31 / BIOS',13,10,0
%elifdef OBS_TASK
hello db 'AXIOM 30 / BIOS',13,10,0
%elifdef COLD_LAB
hello db 'AXIOM 29 / BIOS',13,10,0
%elifdef RESUME_TASK
hello db 'AXIOM 28 / BIOS',13,10,0
%elifdef RECEIPT_TASK
hello db 'AXIOM 27 / BIOS',13,10,0
%else
%ifdef REPAIR84
hello db 'AXIOM 84 / BIOS',13,10,0
%elifdef SET83
hello db 'AXIOM 83 / BIOS',13,10,0
%elifdef JOURNAL82
hello db 'AXIOM 82 / BIOS',13,10,0
%elifdef REVIEW81
hello db 'AXIOM 81 / BIOS',13,10,0
%elifdef ARRIVAL80
hello db 'AXIOM 80 / BIOS',13,10,0
%elifdef REPLACE79
hello db 'AXIOM 79 / BIOS',13,10,0
%elifdef WORK78
hello db 'AXIOM 78 / BIOS',13,10,0
%elifdef CONSTRAIN77
hello db 'AXIOM 77 / BIOS',13,10,0
%else
hello db 'AXIOM 06 / BIOS',13,10,0
%endif
%endif
%endif
%else
hello db 'AXIOM 05 / BIOS',13,10,0
%endif
%else
%ifdef LIBRARY_LAB
hello db 'AXIOM 39 / BIOS',13,10,0
%else
hello db 'AXIOM 04 / BIOS',13,10,0
%endif
%endif
no_cpu db 'HALT CPUID',13,10,0
no_pae db 'HALT PAE/MSR',13,10,0
no_lm db 'HALT LONG_MODE',13,10,0
no_nx db 'HALT NX',13,10,0
no_ram db 'HALT E820',13,10,0
no_a20 db 'HALT A20',13,10,0
cpu_ok db 'CPU PAE MSR LM NX',13,10,0
map_ok db 'E820 OK',13,10,0
map_count dw 0
align 8
gdt:
    dq 0, 0x00cf9b000000ffff, 0x00cf93000000ffff, 0x00af9b000000ffff
gdtr:
    dw $-gdt-1
    dd gdt

bits 32
; Four-level paging, 4KiB leaves. Intermediate pages never grant user access.
%macro page 2
    mov dword [PT+((%1)>>12)*8],(%1)|(%2)
    mov dword [PT+((%1)>>12)*8+4],0x80000000
%endmacro
protected:
    mov ax,DATA
    mov ds,ax
    mov es,ax
    mov ss,ax
    mov esp,STACK_TOP
    xor eax,eax
    mov edi,PML4
    mov ecx,4096
    rep stosd
    mov dword [PML4],0x2003
    mov dword [0x2000],0x3003
    mov dword [0x3000],PT|3
    page 0x1000,3
    page 0x2000,3
    page 0x3000,3
    page 0x4000,3
    page MAP,1
    page IDT_BASE,3
    page GDT_COPY,3
    page 0x1c000,3
    page 0x1f000,3
    page 0x100000,3
%ifdef ARRIVAL80
    mov dword [PT+16*8],0x10001
    mov dword [PT+17*8],0x11001
%ifdef JOURNAL82
    mov dword [PT+18*8],0x12001
    mov dword [PT+19*8],0x13001
    page 0x114000,3
    page 0x115000,3
    page 0x116000,3
%endif
%endif
%ifdef CONSTRAIN77
    page 0xb8000,0x1b
%endif
%ifdef RECONCILE61
    mov dword [PT+16*8],0x10001
    mov dword [PT+17*8],0x11001
    page 0xb8000,0x1b
%ifdef WORKSPACE63
    page 0x114000,3
    page 0x115000,3
%else
%assign addr61 0x110000
%rep 68
    page addr61,3
%assign addr61 addr61+4096
%endrep
%endif
%endif
%ifdef LISP_LAB
%ifdef DESK_LAB
    page 0xb8000,0x1b          ; supervisor RW, NX, uncached VGA page zero
%endif
%ifndef DIRECT75
    page 0xc000,1
%endif
%ifdef NOTE66
    mov dword [PT+16*8],0x10001
    mov dword [PT+17*8],0x11001
%ifdef HISTORY71
    mov dword [PT+18*8],0x12001
%ifdef SHIFT76
    mov dword [PT+19*8],0x13001
%endif
%endif
    page 0x117000,3
%ifdef EDIT67
    page 0x118000,3
    page 0x119000,3
    page 0x11a000,3
%endif
%endif
%ifdef SELECT_LAB
    page 0xd000,1
    page 0xe000,1
%ifdef KEEP_LAB
    mov dword [PT+16*8],0x10001
%ifdef INBOX_LAB
    mov dword [PT+17*8],0x11001
%ifdef FLOW_LAB
    mov dword [PT+18*8],0x12001
    page 0x118000,3
%ifdef LEDGER_LAB
    mov dword [PT+19*8],0x13001
    page 0x119000,3
%ifdef LINK_LAB
    mov dword [PT+20*8],0x14001
    mov dword [PT+21*8],0x15001
    page 0x11a000,3
%endif
%endif
%endif
%endif
    page 0x117000,3
%endif
%endif
    page 0x115000,3
    page 0x116000,3
%endif
%ifdef VAULT_LAB
    mov dword [PT+12*8],0xc001
    page 0xd000,3
%endif
%ifdef BUNDLE_TASK
    ; No staging pages before validation. Never execute a source page.
    page 0xc000,1
    page 0xd000,1
    page 0xe000,1
%ifdef RETRY_TASK
    page 0x10000,1
%endif
%elifdef USER_TASK
%ifndef DIRECT75
    ; Freshly initialized as supervisor-only data. See launch_user.
    page 0x110000,3
    page 0x112000,3
%endif
%endif
    mov dword [PT+8*8],0x8001
    mov dword [PT+9*8],0x9001
    mov eax,cr4
    or eax,1<<5
    mov cr4,eax
    mov eax,PML4
    mov cr3,eax
    mov ecx,EFER
    rdmsr
    or eax,(1<<8)|(1<<11)
    wrmsr
    mov eax,cr0
    or eax,(1<<31)|(1<<16)
    mov cr0,eax
    jmp CODE64:long_entry

bits 64
default abs
long_entry:
    mov rsp,STACK_TOP
    xor ebp,ebp
    ; LTR marks the TSS descriptor busy: use a private data page, not
    ; the original RX bootstrap descriptors. IST1 has its own guard page.
    cld
    mov esi,gdt
    mov edi,GDT_COPY
    mov ecx,4
    rep movsq
    mov rax,0x0000890000000067 | (TSS << 16)
    stosq
    xor eax,eax
    stosq
%ifdef USER_TASK
    mov rax,0x00affb000000ffff  ; CPL3 code, accessed
    stosq
    mov rax,0x00cff3000000ffff  ; CPL3 data, accessed
    stosq
%endif
    mov edi,TSS
    mov ecx,13
    rep stosq
    mov qword [TSS+4],STACK_TOP
    mov qword [TSS+36],IST_END
    mov word [TSS+102],104
    lgdt [rel gdtr64]
    mov ax,TSS_SEL
    ltr ax
    ; Gates 0..31 use IST1 and stop on the first exception. No resume.
    mov edi,IDT_BASE
    mov esi,stubs
    mov ecx,32
.gate:
    mov eax,esi
    stosw
    mov ax,CODE64
    stosw
    mov ax,0x8e01
    stosw
    xor eax,eax              ; handlers all below 64 KiB
    stosw
    stosq
    add esi,16
    loop .gate
%ifdef USER_TASK
    ; Gate 32 is the only ring-3 callable entry. Use TSS.RSP0.
    mov eax,user_done
    stosw
    mov ax,CODE64
    stosw
    mov ax,0xee00
    stosw
    xor eax,eax
    stosw
    stosq
%endif
%ifdef TIMER_TASK
    ; 40 is kernel-only IRQ0 via TSS.RSP0.
%ifdef MAIL_TASK
%ifdef DUAL_TASK
    xor eax,eax                 ; no INT 33: comparison cannot publish
    stosq
    stosq
%else
    ; Separate non-blocking send gate. No user pointers.
    mov eax,send_scalar
    stosw
    mov ax,CODE64
    stosw
    mov ax,0xee00
    stosw
    xor eax,eax
    stosw
    stosq
%endif
%ifdef RULE_TASK
    ; Ordered, scalar-only shadow observations.
    mov eax,sample
    stosw
    mov ax,CODE64
    stosw
    mov ax,0xee00
    stosw
    xor eax,eax
    stosw
    stosq
%ifdef REVIEW_TASK
    mov eax,review_sample
    stosw
    mov ax,CODE64
    stosw
    mov ax,0xee00
    stosw
    xor eax,eax
    stosw
    stosq
    mov ecx,8
%else
    mov ecx,10
%endif
%else
    mov ecx,12
%endif
%else
    xor eax,eax
    mov ecx,14
%endif
    rep stosq
    mov eax,deadline
    stosw
    mov ax,CODE64
    stosw
    mov ax,0x8e00
    stosw
    xor eax,eax
    stosw
    stosq
%endif
%ifdef IDLE_LAB
    ; IRQ1 gate at 41; keyboard allowed only while halted in supervisor.
    mov rax,keyirq55
    stosw
    mov ax,CODE64
    stosw
    mov ax,0x8e00
    stosw
    shr rax,16
    stosw
    xor eax,eax
    stosq
%endif
    lidt [rel idtr]
    ; Freeze the descriptor tables after installing the gates and TSS.
    and dword [PT+10*8],~2
    and dword [PT+11*8],~2
    mov rax,cr3
    mov cr3,rax
    mov rax,0x4158494f4d363421
    mov [0x100000],rax
    cmp [0x100000],rax
    jne fail64
    mov rdi,msg64
    call puts64
    movzx eax,word [rel map_count]
    call hex64
    mov rdi,eol
    call puts64
%ifdef DIRECT75
%ifndef ARCHIVE75
    %error DIRECT75 requires the recovery-only supervisor
%endif
    ; Recovery is selected by the boot medium, never an agent's exit.
    ; IDT, read-only tables, guarded kernel stack and NX are in force.
    cli
    cld
    xor eax,eax
    mov edi,0x115000
    mov ecx,6*4096/8
    rep stosq
    xor edi,edi
    xor esi,esi
    mov eax,0x10000
    call rax
    jmp park
%endif
%ifdef BUNDLE_TASK
    call validate_components
    jc invalid_components
    mov rdi,components_ok
    call puts64
%ifdef TEST_BUNDLE_WRITE
    mov byte [0xc010],0
%elifdef TEST_BUNDLE_EXEC
    mov eax,0xd010
    jmp rax
%endif
%ifdef TRANSLATE_TASK
%ifdef RETRY_TASK
    mov esi,0x10000
    call validate_components.crc_page
    cmp eax,[manager_crc]
    jne invalid_components
    mov dword [PT+16*8+4],0    ; RX only after successful check
    call flush
    jmp retry_start
%elifdef MODULE_TASK
    call validate_module
%endif
    call validate_expression
    jc invalid_expression
%endif
    page 0x110000,3
    page 0x112000,3
    call flush
%endif
%ifdef TEST_UD
    ud2
%elifdef TEST_GUARD
    mov rax,[0x1eff8]
%elifdef TEST_STACK
    mov esp,0x1f000
    push rax
%elifdef TEST_CODE
    mov byte [0x8000],0
%elifdef TEST_NX
    mov byte [0x100000],0xc3
    mov eax,0x100000
    call rax
%endif
%ifdef USER_TASK
%ifdef TIMER_TASK
    jmp start_pair
%else
    jmp launch_user
%endif
%endif
%ifdef LIBRARY_LAB
    jmp library_start
%endif
%ifdef RECONCILE61
    mov eax,0x10000
    call rax
%endif
    mov rdi,ready
    call puts64
park:
    cli
    hlt
    jmp park
fail64:
    mov rdi,mem_error
    call puts64
    jmp park

align 16
stubs:
%assign v 0
%rep 32
%if v!=8 && v!=10 && v!=11 && v!=12 && v!=13 && v!=14 && v!=17 && v!=21 && v!=29 && v!=30
    push byte 0
%endif
    push byte v
    jmp near fault
    align 16,db 0x90
%assign v v+1
%endrep
fault:
    cli
    cld
%ifdef USER_TASK
    cmp qword [rsp+24],0x33
    je user_denied
%endif
%ifdef DESK_LAB
    jmp desk_halt
%endif
    mov rdi,fault_tag
    call puts64
    mov rax,[rsp]
    call hex64
    mov rdi,err_tag
    call puts64
    mov rax,[rsp+8]
    call hex64
    mov rdi,rip_tag
    call puts64
    mov rax,[rsp+16]
    call hex64
    cmp qword [rsp],14
    jne .finish
    mov rdi,cr2_tag
    call puts64
    mov rax,cr2
    call hex64
.finish:
    mov rdi,stopped
    call puts64
    jmp park

hex64:
    mov ecx,16
    mov r8,rax
.next:
    rol r8,4
    mov eax,r8d
    and eax,15
    mov al,[digits+rax]
    call put64
    loop .next
    ret
puts64:
    mov al,[rdi]
    inc rdi
    test al,al
    jz .done
    call put64
    jmp puts64
.done:
    ret
put64:
%ifdef DESK_LAB
    ret
%else
    mov ah,al
    mov dx,0x3fd
.wait:
    in al,dx
    test al,32
    jz .wait
    mov al,ah
    mov dx,0x3f8
    out dx,al
    ret
%endif
%ifdef LIBRARY_LAB
%include "x64/library.inc"
%endif
%ifdef USER_TASK
%include "x64/task.inc"
%ifdef BUNDLE_TASK
%include "x64/bundle.inc"
%ifdef MODULE_TASK
%ifdef RETRY_TASK
section .recovery start=0xa000 vstart=0x10000
%include "x64/retry.inc"
%endif
%include "x64/module.inc"
%ifdef RETRY_TASK
times 4096-($-$$) db 0
section .text
%endif
%endif
%endif
gdtr64 dw 63
    dq GDT_COPY
%ifdef IDLE_LAB
idtr dw 42*16-1
%elifdef TIMER_TASK
idtr dw 41*16-1
%else
idtr dw 33*16-1
%endif
    dq IDT_BASE
%else
gdtr64 dw 47
    dq GDT_COPY
idtr dw 32*16-1
    dq IDT_BASE
%endif
digits db '0123456789ABCDEF'
msg64 db 'LONG64 RAM64 OK E820_COUNT=',0
eol db 13,10,0
ready db 'READY64',13,10,0
mem_error db 'HALT RAM64',13,10,0
fault_tag db 'FAULT VECTOR=',0
err_tag db ' ERROR=',0
rip_tag db ' RIP=',0
cr2_tag db ' CR2=',0
stopped db ' HALTED',13,10,0
%ifdef RULE_TASK
; Fixed offsets for data-only replay. Never copy these bytes into user text.
%ifdef MODULE_TASK
; No embedded source. The module is read from the last data slot.
%elifdef ORDER_TASK
times 0x22a0-($-$$) db 0
proposal db order_end-proposal-1,'(let a (at x) (let b (* 16 s) (: (+ x 1) (if0 (- a 32) b (if0 (- a 40) b (if0 (- a 41) (+ (* 16 u) (+ t 1)) (if0 (- a 42) (+ (* 4 b) 48) (if0 (- a 43) (+ (* 4 b) 16) (if0 (- a 45) (+ (* 4 b) 32) (+ b (if0 (- 120 a) 1 (- a 43))))))))))))'
order_end:
%elifdef CURSOR_TASK
times 0x22d0-($-$$) db 0
proposal db cursor_end-proposal-1,'(let a (at x) (+ (* 256 (+ x 1)) (if0 (- a 32) 0 (if0 (- a 40) 15 (if0 (- a 41) 16 (if0 (- a 42) 4 (if0 (- a 43) 2 (if0 (- a 45) 3 (if0 (- 120 a) 1 (- a 43))))))))))'
cursor_end:
%else
times 0x2300-($-$$) db 0
%ifdef READER_TASK
proposal db reader_end-proposal-1,'(if0 x r (if0 p 0 (let a (at p) (if0 (- a 42) 4 (if0 (- a 43) 2 (if0 (- a 45) 3 (if0 (- 120 a) 1 (- a 43))))))))'
reader_end:
%elifdef NESTED_TASK
proposal db nested_end-proposal-1,'(if0 x r (if0 p 0 (if0 q (if0 (- 120 p) 1 (- p 43)) (if0 (- p 42) 4 (if0 (- p 43) 2 3)))))'
nested_end:
%elifdef TRANSLATE_TASK
proposal db translator_end-proposal-1,'(if0 x 3 (if0 (- x 1) (if0 (- 120 p) 1 (- p 43)) (if0 (- x 2) (if0 (- 120 q) 1 (- q 43)) (if0 (- x 3) (if0 (- r 42) 4 (if0 (- r 43) 2 3)) 0))))'
translator_end:
%elifdef GENERATE_TASK
proposal db gen_end-proposal-1,'(if0 x 3 (if0 (- x 1) 1 (if0 (- x 2) 7 (if0 (- x 3) 4 0))))'
gen_end:
%elifdef BIND_TASK
proposal db bind_end-proposal-1,'(let a (+ x 1) (* a a))'
bind_end:
%elifdef BRANCH_TASK
proposal db branch_end-proposal-1,'(if0 x 0 (- x 1))'
branch_end:
%else
proposal db 7,'(* x 2)'
%endif
%endif
%ifdef BUNDLE_TASK
times 0x2390-($-$$) db 0
component_lengths dd end_a-worker_a, end_b-worker_b, vm_end-vm_only
    db 'AX16'
component_crcs times 3 dd 0      ; filled by pack.py, never by the guest
%ifdef RETRY_TASK
manager_crc dd 0
%endif
%endif
times 0x23c0-($-$$) db 0
%ifdef NESTED_TASK
expression db 13,'(- (* x 2) 3)'
%elifdef TRANSLATE_TASK
expression db 7,'(* x 2)'
    times 8 db 0
%else
; Independent supervisor fixture. Default contract: 2 units/job.
contract:
%assign i 0
%rep 51
    db 2*i
%assign i i+1
%endrep
%endif
%endif
%ifdef RETURN86
%include "x64/return86.inc"
%endif
times 0x2400-($-$$) db 0
%ifdef RECONCILE61
%ifdef PAIR65
    incbin 'build/pair65.bin'
%elifdef EDIT64
    incbin 'build/edit64.bin'
%elifdef WORKSPACE63
    incbin 'build/workspace.bin'
%elifdef BATCH62
    incbin 'build/check62.bin'
%else
    incbin 'build/reconcile.bin'
%endif
    times 0x4400-($-$$) db 0
%endif
%ifdef LISP_LAB
%ifndef DIRECT75
    incbin 'build/bootstrap.dat'
%endif
%ifdef NOTE66
times 0x4800-($-$$) db 0
%ifdef HISTORY71
%ifdef PEER76
    %define INCIDENT_BIN 'build/peer76.bin'
%elifdef RESCUE76
    %define INCIDENT_BIN 'build/rescue76.bin'
%elifdef SHIFT76
    %define INCIDENT_BIN 'build/shift76.bin'
%elifdef CLEAN75
    %define INCIDENT_BIN 'build/clean75.bin'
%elifdef ARCHIVE75
    %define INCIDENT_BIN 'build/archive75.bin'
%elifdef CYCLE74
    %define INCIDENT_BIN 'build/cycle74.bin'
%elifdef UNIQUE73
    %define INCIDENT_BIN 'build/unique73.bin'
%elifdef FRESH72
    %define INCIDENT_BIN 'build/fresh72.bin'
%else
    %define INCIDENT_BIN 'build/history71.bin'
%endif
    incbin INCIDENT_BIN,0,8192
    times 0x6c00-($-$$) db 0
    incbin INCIDENT_BIN,8192
%elifdef POLICY70
    incbin 'build/policy70.bin'
%elifdef TRIAL69
    incbin 'build/trial69.bin'
%elifdef COMPILE68
    incbin 'build/compile68.bin'
%elifdef EDIT67
    incbin 'build/edit67.bin'
%else
    incbin 'build/note66.bin'
%endif
%ifdef HISTORY71
%ifdef SHIFT76
times 0x8c00-($-$$) db 0
%else
times 0x7c00-($-$$) db 0
%endif
%else
times 0x6800-($-$$) db 0
%endif
%endif
%ifdef SELECT_LAB
%ifdef INBOX_LAB
    incbin 'build/inbox.dat'
%elifdef KEEP_LAB
    incbin 'build/keep.dat'
%else
    incbin 'build/selection.dat'
%endif
%include "x64/select_screen.inc"
%endif
%endif
%ifdef VAULT_LAB
times 0x4800-($-$$) db 0
%include "x64/vault.inc"
times 0x5400-($-$$) db 0
%endif
%ifdef BUNDLE_TASK
section .workers
times 1474560-0x4c00-($-$$) db 0
%else
%ifdef KEEP_LAB
section .journal start=0xc400 vstart=0x10000
%include "x64/vault.inc"
%ifdef INBOX_LAB
times 8192-($-$$) db 0
%else
times 4096-($-$$) db 0
%endif
%ifdef FLOW_LAB
times 0x2400-($-$$) db 0
section .flow start=0xe800 vstart=0x12000
%include "x64/flow.inc"
times 4096-($-$$) db 0
%ifdef LEDGER_LAB
%include "x64/ledger.inc"
%include "x64/ledger_ui.inc"
times 8192-($-$$) db 0
%endif
%ifdef LINK_LAB
times 0x2400-($-$$) db 0
section .link start=0x10c00 vstart=0x14000
%ifdef PAIR_LAB
%include "x64/pair.inc"
%else
%include "x64/link.inc"
%endif
times 8192-($-$$) db 0
times 1474560-0x9000-($-$$) db 0
%else
times 1474560-0x6c00-($-$$) db 0
%endif
%else
times 1474560-0x4800-($-$$) db 0
%endif
%else
%ifdef ARRIVAL80
section .incident start=0xa000 vstart=0x10000
%include "x64/arrival80.inc"
%ifdef JOURNAL82
%include "x64/recover82.inc"
%ifdef PREVIEW90
%include "x64/preview90.inc"
%ifdef PAUSE94
%include "x64/pause94.inc"
%ifdef RUN95
%include "x64/run95.inc"
%endif
%endif
%endif
times 0x2400-($-$$) db 0
%ifdef CRITICAL88
incbin JOURNAL88
%elifdef REPAIR84
incbin 'build/mend84.bin'
%elifdef REVIEWER83
incbin 'build/accept83.bin'
%elifdef SET83
incbin 'build/dispatch83.bin'
%else
incbin 'build/journal82.bin'
%endif
times 0x4400-($-$$) db 0
%else
times 8192-($-$$) db 0
%endif
times 1474560-0x2400-($-$$) db 0
%else
times 1474560-($-$$) db 0
%endif
%endif
%endif
