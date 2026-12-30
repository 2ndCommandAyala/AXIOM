ENTRY(gate77)
SECTIONS {
    . = 0;
    .text : { *(.text .text.*) }
    ASSERT(gate77 == 0, "gate must start at offset zero")
    .other : { *(.data* .rodata* .bss* COMMON) }
    ASSERT(SIZEOF(.other) == 0, "unexpected external checker data")
    /DISCARD/ : { *(.note* .comment* .eh_frame*) }
}
